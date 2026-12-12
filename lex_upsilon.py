"""
LEX-℧ (p2-stable Dialect) Reference Lexer, Parser, Canonicalizer,
Static Stratifier, Guarded-Recursion + Wick-Damping Analyzer, and Evaluator.

Design invariants verified by this module:
1. Bijective ASCII <-> Unicode tokenization into a single canonical AST.
2. Zero duplicate module definitions within a construct.
3. Epoch-Freeze: static rejection of writes to `℧.lex` or `℧.modules`.
4. Step-Indexed Guarded Recursion (Nakano 2000 / Birkedal 2011) & Wick-Rotated
   Contraction Damping: static rejection of unguarded self-evaluation,
   requiring `box(expr, anchor(ground), fuel N[, wick tau])`.
5. Quantum Cognition State Formalism (Busemeyer & Bruza 2012) & Full p2.8-FACRM
   Pipeline: Born-weighted Type-A superposition (`Superpose<T>`), Type-B artifact
   rejection, 4-mode fallacy scan (`Γ`), falsification/Steelman checks,
   heterological coherence check (`reflect`), and 6-component `ε` (`introspective_delta`).
"""

from __future__ import annotations

import calendar
import datetime as dt
import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Set, Tuple


class DslError(Exception):
    """Base error for LEX-℧ / p2-stable violations."""


class LexError(DslError):
    """Lexical error."""


class ParseError(DslError):
    """Syntactic / grammar error."""


class StaticStabilityError(DslError):
    """Violates DSL-stability invariants (duplicate module, epoch-freeze, unguarded recursion)."""


class EvaluationError(DslError):
    """Runtime error or Bottom (⊥) error algebra trigger."""


# ---------------------------------------------------------------------------
# 1. Lexer (Bijective ASCII <-> Unicode)
# ---------------------------------------------------------------------------

KEYWORDS = {
    "construct", "epoch", "strata", "lex", "evidence", "audit", "trace",
    "frozen", "append_only", "epistemic", "stage", "pipeline",
    "require", "else", "if", "return", "true", "false",
    "box", "anchor", "fuel", "wick", "compose", "BOTTOM",
    "Type", "Bool", "Int", "Float", "Money", "Date", "Duration", "String", "Lex", "Evidence",
    "Grade", "FallacyVec", "Verdict", "Proposal", "State", "Bottom",
    "Box", "Superpose", "Balance", "List", "Map",
}


@dataclass(frozen=True)
class MoneyValue:
    """Exact integer-cent currency value preventing IEEE-754 float drift."""

    cents: int
    currency: str = "EUR"

    @classmethod
    def from_amount(cls, amount: str | int | float | Decimal, currency: str = "EUR") -> "MoneyValue":
        dec = Decimal(str(amount))
        cents = int((dec * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return cls(cents=cents, currency=currency.upper())

    def to_decimal(self) -> Decimal:
        return Decimal(self.cents) / Decimal(100)

    def __str__(self) -> str:
        sign = "-" if self.cents < 0 else ""
        abs_c = abs(self.cents)
        return f"{sign}{abs_c // 100}.{abs_c % 100:02d} {self.currency}"

    def _check_currency(self, other: "MoneyValue") -> None:
        if self.currency != other.currency:
            raise EvaluationError(f"BOTTOM(CURRENCY_MISMATCH: {self.currency} vs {other.currency})")

    def __add__(self, other: Any) -> "MoneyValue":
        if not isinstance(other, MoneyValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money + requires Money)")
        self._check_currency(other)
        return MoneyValue(self.cents + other.cents, self.currency)

    def __sub__(self, other: Any) -> "MoneyValue":
        if not isinstance(other, MoneyValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money - requires Money)")
        self._check_currency(other)
        return MoneyValue(self.cents - other.cents, self.currency)

    def __mul__(self, factor: Any) -> "MoneyValue":
        if isinstance(factor, bool) or not isinstance(factor, (int, float, Decimal)):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money * requires numeric factor)")
        scaled = (Decimal(self.cents) * Decimal(str(factor))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return MoneyValue(int(scaled), self.currency)

    def __rmul__(self, factor: Any) -> "MoneyValue":
        return self.__mul__(factor)

    def __truediv__(self, other: Any) -> Any:
        """Split money by a scalar (rounded half-up) or return the exact ratio between two amounts."""
        if isinstance(other, MoneyValue):
            self._check_currency(other)
            if other.cents == 0:
                raise EvaluationError("BOTTOM(DIVISION_BY_ZERO: Money / Money)")
            return Decimal(self.cents) / Decimal(other.cents)
        if isinstance(other, bool) or not isinstance(other, (int, float, Decimal)):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money / requires numeric factor or Money)")
        divisor = Decimal(str(other))
        if divisor == 0:
            raise EvaluationError("BOTTOM(DIVISION_BY_ZERO: Money / 0)")
        scaled = (Decimal(self.cents) / divisor).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return MoneyValue(int(scaled), self.currency)

    def __neg__(self) -> "MoneyValue":
        return MoneyValue(-self.cents, self.currency)

    def __lt__(self, other: Any) -> bool:
        if not isinstance(other, MoneyValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money comparison requires Money)")
        self._check_currency(other)
        return self.cents < other.cents

    def __le__(self, other: Any) -> bool:
        if not isinstance(other, MoneyValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money comparison requires Money)")
        self._check_currency(other)
        return self.cents <= other.cents

    def __gt__(self, other: Any) -> bool:
        if not isinstance(other, MoneyValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money comparison requires Money)")
        self._check_currency(other)
        return self.cents > other.cents

    def __ge__(self, other: Any) -> bool:
        if not isinstance(other, MoneyValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Money comparison requires Money)")
        self._check_currency(other)
        return self.cents >= other.cents


@dataclass(frozen=True)
class DurationValue:
    """Exact calendar duration supporting days, months (with end-of-month clamping), years, and hours."""

    days: int = 0
    months: int = 0
    years: int = 0
    hours: int = 0

    def __add__(self, other: Any) -> "DurationValue":
        if not isinstance(other, DurationValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Duration + requires Duration)")
        return DurationValue(
            days=self.days + other.days,
            months=self.months + other.months,
            years=self.years + other.years,
            hours=self.hours + other.hours,
        )


@dataclass(frozen=True)
class DateValue:
    """Exact ISO calendar date supporting statutory deadline arithmetic (§§ 187, 188, 193 BGB)."""

    value: dt.date

    @classmethod
    def parse_iso(cls, iso_str: str) -> "DateValue":
        return cls(value=dt.date.fromisoformat(iso_str.strip()))

    def add_duration(self, dur: DurationValue) -> "DateValue":
        total_months = self.value.month - 1 + dur.months + dur.years * 12
        year = self.value.year + total_months // 12
        month = total_months % 12 + 1
        max_day = calendar.monthrange(year, month)[1]
        day = min(self.value.day, max_day)
        shifted = dt.date(year, month, day) + dt.timedelta(days=dur.days)
        return DateValue(shifted)

    def __add__(self, other: Any) -> "DateValue":
        if isinstance(other, DurationValue):
            return self.add_duration(other)
        raise EvaluationError("BOTTOM(TYPE_MISMATCH: Date + requires Duration)")

    def __sub__(self, other: Any) -> Any:
        if isinstance(other, DurationValue):
            return self.add_duration(DurationValue(-other.days, -other.months, -other.years, -other.hours))
        if isinstance(other, DateValue):
            return (self.value - other.value).days
        raise EvaluationError("BOTTOM(TYPE_MISMATCH: Date - requires Date or Duration)")

    def __lt__(self, other: Any) -> bool:
        if not isinstance(other, DateValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Date comparison requires Date)")
        return self.value < other.value

    def __le__(self, other: Any) -> bool:
        if not isinstance(other, DateValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Date comparison requires Date)")
        return self.value <= other.value

    def __gt__(self, other: Any) -> bool:
        if not isinstance(other, DateValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Date comparison requires Date)")
        return self.value > other.value

    def __ge__(self, other: Any) -> bool:
        if not isinstance(other, DateValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: Date comparison requires Date)")
        return self.value >= other.value

    def __str__(self) -> str:
        return self.value.isoformat()


def easter_sunday(year: int) -> dt.date:
    """Anonymous Gregorian (Meeus/Jones/Butcher) algorithm for the Easter Sunday of `year`."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def german_nationwide_holidays(year: int) -> frozenset:
    """Bundeseinheitliche gesetzliche Feiertage (§ 193 BGB, alle Länder gemeinsam)."""
    easter = easter_sunday(year)
    return frozenset(
        {
            dt.date(year, 1, 1),    # Neujahr
            easter - dt.timedelta(days=2),   # Karfreitag
            easter + dt.timedelta(days=1),   # Ostermontag
            dt.date(year, 5, 1),    # Tag der Arbeit
            easter + dt.timedelta(days=39),  # Christi Himmelfahrt
            easter + dt.timedelta(days=50),  # Pfingstmontag
            dt.date(year, 10, 3),   # Tag der Deutschen Einheit
            dt.date(year, 12, 25),  # 1. Weihnachtstag
            dt.date(year, 12, 26),  # 2. Weihnachtstag
        }
    )


def statutory_deadline(
    event: "DateValue",
    duration: "DurationValue",
    begin_frist: bool = False,
    extend_to_next_workday: bool = True,
    holidays_extra: frozenset = frozenset(),
) -> "DateValue":
    """Compute a statutory German deadline under §§ 187, 188, 193 BGB.

    - § 187 Abs. 1 BGB (Ereignisfrist): the event day is not counted, so the period
      starts the following day; `begin_frist=False`.
    - § 187 Abs. 2 S. 1 BGB (Beginnfrist): the event day counts as day one, i.e. the
      period is shortened by one day; `begin_frist=True`.
    - § 188 Abs. 2 BGB: month/year periods end on the day of the final month that
      corresponds by number to the event day (clamped to the month's last day).
    - § 193 BGB: a deadline falling on a Saturday, Sunday or public holiday is
      extended to the next working day.
    Relation to duration: days are applied after the calendar shift; a positive
    month/year duration is a `§ 188 Abs. 2` calendar period, so only days get the
    `§ 187` offset when a calendar period is already present.
    """
    day_offset = -1 if begin_frist else 0
    if duration.months or duration.years:
        shifted = event.add_duration(DurationValue(months=duration.months, years=duration.years)).value
        end_dt = shifted + dt.timedelta(days=duration.days + day_offset + duration.hours // 24)
    else:
        end_dt = event.value + dt.timedelta(days=duration.days + day_offset + duration.hours // 24)

    if extend_to_next_workday:
        for _ in range(8):
            year_holidays = german_nationwide_holidays(end_dt.year) | holidays_extra
            if end_dt.weekday() < 5 and end_dt not in year_holidays:
                break
            end_dt += dt.timedelta(days=1)
    return DateValue(end_dt)


def sum_money(items: Any, currency: str = "EUR") -> "MoneyValue":
    """Deterministic Money folding for list/tuple aggregates over one currency."""
    total = MoneyValue(0, str(currency).upper())
    for item in list(items):
        if not isinstance(item, MoneyValue):
            raise EvaluationError("BOTTOM(TYPE_MISMATCH: sum_money requires Money items)")
        total = total + item
    return total


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int


def tokenize(source: str) -> List[Token]:
    """Tokenize LEX-℧ source, normalizing ASCII and Unicode operators identically."""
    tokens: List[Token] = []
    i = 0
    n = len(source)
    line = 1
    col = 1

    def advance(count: int = 1) -> None:
        nonlocal i, line, col
        for _ in range(count):
            if i < n and source[i] == "\n":
                line += 1
                col = 1
            else:
                col += 1
            i += 1

    while i < n:
        ch = source[i]

        if ch.isspace():
            advance()
            continue

        if source.startswith("//", i):
            while i < n and source[i] != "\n":
                advance()
            continue

        if source.startswith("/*", i):
            start_line, start_col = line, col
            advance(2)
            while i < n and not source.startswith("*/", i):
                advance()
            if i >= n:
                raise LexError(f"Unterminated block comment at {start_line}:{start_col}")
            advance(2)
            continue

        tok_line, tok_col = line, col

        two_char_map = [
            ("->s", "IMPLS"),
            ("→ₛ", "IMPLS"),
            ("(+)", "SUP"),
            ("::", "COLONCOLON"),
            (":=", "BIND"),
            ("~>", "EMIT"),
            ("=>", "MAPSTO"),
            ("->", "IMPL"),
            ("&&", "AND"),
            ("||", "OR"),
            ("==", "EQ"),
            ("!=", "NEQ"),
            ("<=", "LE"),
            (">=", "GE"),
        ]
        matched = False
        for lit, kind in two_char_map:
            if source.startswith(lit, i):
                tokens.append(Token(kind, lit, tok_line, tok_col))
                advance(len(lit))
                matched = True
                break
        if matched:
            continue

        one_char_map = {
            "℧": "UPSILON",
            "≔": "BIND",
            "⇾": "EMIT",
            "↦": "MAPSTO",
            "→": "IMPL",
            "⨁": "SUP",
            "∧": "AND",
            "∨": "OR",
            "¬": "NOT",
            "!": "NOT",
            "∘": "COMPOSE",
            "□": "BOX",
            "⚓": "ANCHOR",
            "⊢": "REQUIRE",
            "⊥": "BOTTOM",
            "@": "AT",
            "{": "LBRACE",
            "}": "RBRACE",
            "(": "LPAREN",
            ")": "RPAREN",
            "[": "LBRACK",
            "]": "RBRACK",
            "<": "LT",
            ">": "GT",
            ":": "COLON",
            ";": "SEMI",
            ",": "COMMA",
            ".": "DOT",
            "+": "PLUS",
            "-": "MINUS",
            "*": "STAR",
            "/": "SLASH",
        }
        if ch in one_char_map:
            tokens.append(Token(one_char_map[ch], ch, tok_line, tok_col))
            advance()
            continue

        if ch == "|":
            advance()
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                advance()
            ident = source[start:i]
            if not ident or i >= n or source[i] not in ("⟩", ">"):
                raise LexError(f"Malformed state ket literal at {tok_line}:{tok_col}")
            advance()
            tokens.append(Token("KET_LIT", ident, tok_line, tok_col))
            continue

        if ch == '"':
            advance()
            chars: List[str] = []
            while i < n and source[i] != '"':
                if source[i] == "\\":
                    advance()
                    if i >= n:
                        raise LexError(f"Unterminated escape in string at {tok_line}:{tok_col}")
                    esc = source[i]
                    chars.append({"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}.get(esc, esc))
                    advance()
                else:
                    chars.append(source[i])
                    advance()
            if i >= n:
                raise LexError(f"Unterminated string literal at {tok_line}:{tok_col}")
            advance()
            tokens.append(Token("STRING_LIT", "".join(chars), tok_line, tok_col))
            continue

        if ch.isdigit():
            start = i
            while i < n and source[i].isdigit():
                advance()
            if i < n and source[i] == "." and (i + 1 < n and source[i + 1].isdigit()):
                advance()
                while i < n and source[i].isdigit():
                    advance()
                tokens.append(Token("FLOAT_LIT", source[start:i], tok_line, tok_col))
            else:
                tokens.append(Token("INT_LIT", source[start:i], tok_line, tok_col))
            continue

        if ch.isalpha() or ch == "_":
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                advance()
            word = source[start:i]
            if word == "U":
                tokens.append(Token("UPSILON", "U", tok_line, tok_col))
            elif word == "Grade" and source.startswith("::", i):
                advance(2)
                if i >= n or source[i] not in ("A", "B", "C", "D", "E"):
                    raise LexError(f"Invalid Grade literal at {tok_line}:{tok_col}")
                grade = source[i]
                advance()
                if i < n and (source[i].isalnum() or source[i] == "_"):
                    raise LexError(f"Invalid Grade literal suffix at {tok_line}:{tok_col}")
                tokens.append(Token("GRADE_LIT", grade, tok_line, tok_col))
            elif word == "BOTTOM":
                tokens.append(Token("BOTTOM", "BOTTOM", tok_line, tok_col))
            elif word == "box":
                tokens.append(Token("BOX", "box", tok_line, tok_col))
            elif word == "anchor":
                tokens.append(Token("ANCHOR", "anchor", tok_line, tok_col))
            elif word == "require":
                tokens.append(Token("REQUIRE", "require", tok_line, tok_col))
            elif word == "compose":
                tokens.append(Token("COMPOSE", "compose", tok_line, tok_col))
            elif word in ("true", "false"):
                tokens.append(Token("BOOL_LIT", word, tok_line, tok_col))
            elif word == "construct":
                tokens.append(Token("CONSTRUCT", word, tok_line, tok_col))
            elif word in KEYWORDS:
                tokens.append(Token(word.upper(), word, tok_line, tok_col))
            else:
                tokens.append(Token("IDENT", word, tok_line, tok_col))
            continue

        raise LexError(f"Unexpected character {ch!r} at {tok_line}:{tok_col}")

    tokens.append(Token("EOF", "", line, col))
    return tokens


# ---------------------------------------------------------------------------
# 2. Canonical AST Nodes
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StratumDecl:
    name: str
    type_name: str
    mutability: str


@dataclass(frozen=True)
class Param:
    name: str
    type_name: str


@dataclass(frozen=True)
class ModuleDecl:
    name: str
    params: Tuple[Param, ...]
    return_type: str
    stage: Optional[int]
    body: Tuple[Any, ...]


@dataclass(frozen=True)
class LawDecl:
    ref: str
    text: str


@dataclass(frozen=True)
class ConstructDecl:
    name: str
    version: str
    epoch: int
    strata: Tuple[StratumDecl, ...]
    modules: Tuple[ModuleDecl, ...]
    pipeline: Tuple[str, ...]
    laws: Tuple[LawDecl, ...] = ()


@dataclass(frozen=True)
class DefaultBranch:
    label: str
    exception_of: str
    cond: Any
    expr: Any


@dataclass(frozen=True)
class DefaultScopeStmt:
    target: str
    branches: Tuple[DefaultBranch, ...]


@dataclass(frozen=True)
class LetStmt:
    name: str
    expr: Any


@dataclass(frozen=True)
class EmitStmt:
    target_path: Tuple[str, ...]
    expr: Any


@dataclass(frozen=True)
class ErrorExpr:
    code: str
    message: Optional[str]


@dataclass(frozen=True)
class RequireStmt:
    cond: Any
    error: Optional[ErrorExpr]


@dataclass(frozen=True)
class IfStmt:
    cond: Any
    then_body: Tuple[Any, ...]
    else_body: Tuple[Any, ...]


@dataclass(frozen=True)
class ReturnStmt:
    expr: Any


@dataclass(frozen=True)
class BinOp:
    op: str
    left: Any
    right: Any


@dataclass(frozen=True)
class UnaryOp:
    op: str
    operand: Any


@dataclass(frozen=True)
class BoxExpr:
    expr: Any
    anchor: Any
    fuel: Optional[int]
    wick: Optional[float] = None


@dataclass(frozen=True)
class CallExpr:
    name: str
    args: Tuple[Any, ...]


@dataclass(frozen=True)
class PathExpr:
    parts: Tuple[str, ...]


@dataclass(frozen=True)
class RecordLit:
    fields: Tuple[Tuple[str, Any], ...]


@dataclass(frozen=True)
class ListLit:
    items: Tuple[Any, ...]


@dataclass(frozen=True)
class Literal:
    kind: str
    value: Any


# ---------------------------------------------------------------------------
# 3. Recursive-Descent Parser
# ---------------------------------------------------------------------------

class Parser:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def match(self, *kinds: str) -> Optional[Token]:
        if self.peek().kind in kinds:
            tok = self.peek()
            self.pos += 1
            return tok
        return None

    def expect(self, *kinds: str) -> Token:
        tok = self.peek()
        if tok.kind not in kinds:
            raise ParseError(
                f"Expected {' or '.join(kinds)}, got {tok.kind} ({tok.value!r}) at {tok.line}:{tok.col}"
            )
        self.pos += 1
        return tok

    def parse_program(self) -> ConstructDecl:
        self.expect("CONSTRUCT", "UPSILON")
        name = self.expect("IDENT").value
        self.expect("AT")
        version = self.expect("STRING_LIT").value
        epoch = 1
        if self.match("EPOCH"):
            epoch = int(self.expect("INT_LIT").value)
        self.expect("LBRACE")

        strata: List[StratumDecl] = []
        modules: List[ModuleDecl] = []
        pipeline: List[str] = []
        laws: List[LawDecl] = []
        seen_strata = False
        seen_pipeline = False

        while self.peek().kind != "RBRACE":
            if self.peek().kind == "STRATA":
                if seen_strata:
                    raise ParseError(f"Duplicate strata block at {self.peek().line}:{self.peek().col}")
                seen_strata = True
                strata = self.parse_strata()
            elif self.peek().kind == "IDENT" and self.peek().value == "law":
                self.pos += 1
                ref = self.expect("STRING_LIT").value
                self.expect("COLON")
                txt = self.expect("STRING_LIT").value
                self.expect("SEMI")
                laws.append(LawDecl(ref=ref, text=txt))
            elif self.peek().kind == "COLONCOLON":
                modules.append(self.parse_module())
            elif self.peek().kind == "PIPELINE":
                if seen_pipeline:
                    raise ParseError(f"Duplicate pipeline block at {self.peek().line}:{self.peek().col}")
                seen_pipeline = True
                pipeline = self.parse_pipeline()
            else:
                tok = self.peek()
                raise ParseError(f"Unexpected block token {tok.kind} at {tok.line}:{tok.col}")

        self.expect("RBRACE")
        self.expect("EOF")
        return ConstructDecl(
            name=name,
            version=version,
            epoch=epoch,
            strata=tuple(strata),
            modules=tuple(modules),
            pipeline=tuple(pipeline),
            laws=tuple(laws),
        )

    def parse_strata(self) -> List[StratumDecl]:
        self.expect("STRATA")
        self.expect("LBRACE")
        entries: List[StratumDecl] = []
        while self.peek().kind != "RBRACE":
            sname = self.expect("LEX", "EVIDENCE", "AUDIT", "TRACE").value
            self.expect("COLON")
            tname = self.parse_type_expr()
            mut = self.expect("FROZEN", "APPEND_ONLY", "EPISTEMIC", "TRACE").value
            self.expect("SEMI")
            entries.append(StratumDecl(sname, tname, mut))
        self.expect("RBRACE")
        return entries

    def parse_type_expr(self) -> str:
        tok = self.peek()
        simple = {
            "TYPE", "BOOL", "INT", "FLOAT", "MONEY", "DATE", "DURATION", "STRING", "LEX", "EVIDENCE",
            "GRADE", "FALLACYVEC", "VERDICT", "PROPOSAL", "STATE", "BOTTOM",
        }
        if tok.kind in simple:
            self.pos += 1
            return "Bottom" if tok.kind == "BOTTOM" else tok.value
        if tok.kind in ("BOX", "SUPERPOSE", "BALANCE", "LIST"):
            self.pos += 1
            base = "Box" if tok.kind == "BOX" else tok.value
            self.expect("LT")
            inner = self.parse_type_expr()
            self.expect("GT")
            return f"{base}<{inner}>"
        if tok.kind == "MAP":
            self.pos += 1
            self.expect("LT")
            k = self.parse_type_expr()
            self.expect("COMMA")
            v = self.parse_type_expr()
            self.expect("GT")
            return f"Map<{k},{v}>"
        raise ParseError(f"Expected type expression, got {tok.kind} at {tok.line}:{tok.col}")

    def parse_module(self) -> ModuleDecl:
        self.expect("COLONCOLON")
        name = self.expect("IDENT").value
        self.expect("LPAREN")
        params: List[Param] = []
        if self.peek().kind != "RPAREN":
            while True:
                pname = self.expect("IDENT").value
                self.expect("COLON")
                ptype = self.parse_type_expr()
                params.append(Param(pname, ptype))
                if not self.match("COMMA"):
                    break
        self.expect("RPAREN")
        self.expect("COLON")
        ret_type = self.parse_type_expr()
        stage = None
        if self.match("STAGE"):
            stage = int(self.expect("INT_LIT").value)
        self.expect("MAPSTO")
        self.expect("LBRACE")
        body = self.parse_stmt_list()
        self.expect("RBRACE")
        return ModuleDecl(name, tuple(params), ret_type, stage, tuple(body))

    def parse_pipeline(self) -> List[str]:
        self.expect("PIPELINE")
        self.expect("LBRACE")
        mods: List[str] = []
        if self.peek().kind != "RBRACE":
            while True:
                mods.append(self.expect("IDENT").value)
                if not self.match("COMMA"):
                    break
        self.expect("RBRACE")
        return mods

    def parse_stmt_list(self) -> List[Any]:
        stmts: List[Any] = []
        while self.peek().kind != "RBRACE":
            stmts.append(self.parse_stmt())
        return stmts

    def parse_stmt(self) -> Any:
        tok = self.peek()
        if tok.kind == "REQUIRE":
            self.pos += 1
            cond = self.parse_expr()
            err = None
            if self.match("ELSE"):
                err = self.parse_error_expr()
            self.expect("SEMI")
            return RequireStmt(cond, err)
        if tok.kind == "IF":
            self.pos += 1
            cond = self.parse_expr()
            self.expect("LBRACE")
            then_b = self.parse_stmt_list()
            self.expect("RBRACE")
            else_b: List[Any] = []
            if self.match("ELSE"):
                self.expect("LBRACE")
                else_b = self.parse_stmt_list()
                self.expect("RBRACE")
            return IfStmt(cond, tuple(then_b), tuple(else_b))
        if tok.kind == "RETURN":
            self.pos += 1
            val = self.parse_expr()
            self.expect("SEMI")
            return ReturnStmt(val)
        if tok.kind == "UPSILON":
            self.pos += 1
            parts = ["℧"]
            self.expect("DOT")
            parts.append(self.expect("IDENT", "LEX", "EVIDENCE", "AUDIT", "TRACE").value)
            while self.match("DOT"):
                parts.append(self.expect("IDENT", "LEX", "EVIDENCE", "AUDIT", "TRACE").value)
            self.expect("EMIT")
            val = self.parse_expr()
            self.expect("SEMI")
            return EmitStmt(tuple(parts), val)
        if tok.kind == "IDENT" and tok.value == "default_scope" and self.pos + 2 < len(self.tokens) and self.tokens[self.pos + 2].kind == "LBRACE":
            self.pos += 1
            target = self.expect("IDENT").value
            self.expect("LBRACE")
            branches: List[DefaultBranch] = []
            while self.peek().kind != "RBRACE":
                lbl = ""
                exc = ""
                kw = self.expect("IDENT").value
                if kw == "base":
                    lbl = self.expect("STRING_LIT").value
                elif kw == "exception":
                    # The exception's own label names the branch; `base <label>`
                    # names the branch it overrides. Assigning the base label to
                    # `label` (as an earlier version did) made every exception
                    # indistinguishable from the branch it was meant to beat.
                    exc = self.expect("STRING_LIT").value
                    if self.peek().kind == "IDENT" and self.peek().value == "base":
                        self.pos += 1
                        lbl = self.expect("STRING_LIT").value
                else:
                    raise ParseError(f"Expected 'base' or 'exception' in default_scope, got {kw!r}")
                when_kw = self.expect("IDENT").value
                if when_kw != "when":
                    raise ParseError(f"Expected 'when' in default_scope, got {when_kw!r}")
                cond = self.parse_expr()
                self.expect("MAPSTO")
                val_expr = self.parse_expr()
                self.expect("SEMI")
                branches.append(DefaultBranch(label=lbl, exception_of=exc, cond=cond, expr=val_expr))
            self.expect("RBRACE")
            return DefaultScopeStmt(target=target, branches=tuple(branches))
        if tok.kind == "IDENT":
            name = self.expect("IDENT").value
            self.expect("BIND")
            val = self.parse_expr()
            self.expect("SEMI")
            return LetStmt(name, val)
        raise ParseError(f"Expected statement, got {tok.kind} ({tok.value!r}) at {tok.line}:{tok.col}")

    def parse_error_expr(self) -> ErrorExpr:
        self.expect("BOTTOM")
        self.expect("LPAREN")
        code = self.expect("IDENT").value
        msg = None
        if self.match("COMMA"):
            msg = self.expect("STRING_LIT").value
        self.expect("RPAREN")
        return ErrorExpr(code, msg)

    def parse_expr(self) -> Any:
        return self.parse_impl()

    def parse_impl(self) -> Any:
        left = self.parse_or()
        while self.peek().kind in ("IMPL", "IMPLS"):
            op_tok = self.peek()
            self.pos += 1
            op = "->s" if op_tok.kind == "IMPLS" else "->"
            right = self.parse_or()
            left = BinOp(op, left, right)
        return left

    def parse_or(self) -> Any:
        left = self.parse_and()
        while self.match("OR"):
            left = BinOp("||", left, self.parse_and())
        return left

    def parse_and(self) -> Any:
        left = self.parse_cmp()
        while self.match("AND"):
            left = BinOp("&&", left, self.parse_cmp())
        return left

    def parse_cmp(self) -> Any:
        left = self.parse_sup()
        while self.peek().kind in ("EQ", "NEQ", "LE", "GE", "LT", "GT"):
            op = self.peek().value
            self.pos += 1
            left = BinOp(op, left, self.parse_sup())
        return left

    def parse_sup(self) -> Any:
        left = self.parse_add()
        while self.match("SUP"):
            left = BinOp("(+)", left, self.parse_add())
        return left

    def parse_add(self) -> Any:
        left = self.parse_mul()
        while self.peek().kind in ("PLUS", "MINUS"):
            op = self.peek().value
            self.pos += 1
            left = BinOp(op, left, self.parse_mul())
        return left

    def parse_mul(self) -> Any:
        left = self.parse_unary()
        while self.peek().kind in ("STAR", "SLASH", "COMPOSE"):
            tok = self.peek()
            self.pos += 1
            op = "compose" if tok.kind == "COMPOSE" else tok.value
            left = BinOp(op, left, self.parse_unary())
        return left

    def parse_unary(self) -> Any:
        if self.match("NOT"):
            return UnaryOp("!", self.parse_unary())
        if self.peek().kind == "MINUS":
            self.pos += 1
            return UnaryOp("-", self.parse_unary())
        return self.parse_modal()

    def parse_modal(self) -> Any:
        if self.match("BOX"):
            self.expect("LPAREN")
            inner = self.parse_expr()
            self.expect("COMMA")
            self.expect("ANCHOR")
            self.expect("LPAREN")
            anchor_expr = self.parse_expr()
            self.expect("RPAREN")
            fuel = None
            wick = None
            while self.match("COMMA"):
                if self.match("FUEL"):
                    fuel = int(self.expect("INT_LIT").value)
                elif self.match("WICK"):
                    num_tok = self.expect("FLOAT_LIT", "INT_LIT")
                    wick = float(num_tok.value)
                else:
                    tok = self.peek()
                    raise ParseError(f"Expected 'fuel' or 'wick' in box(...), got {tok.kind} at {tok.line}:{tok.col}")
            self.expect("RPAREN")
            return BoxExpr(inner, anchor_expr, fuel, wick)
        return self.parse_primary()

    def parse_primary(self) -> Any:
        tok = self.peek()
        if tok.kind == "INT_LIT":
            self.pos += 1
            return Literal("int", int(tok.value))
        if tok.kind == "FLOAT_LIT":
            self.pos += 1
            return Literal("float", float(tok.value))
        if tok.kind == "STRING_LIT":
            self.pos += 1
            return Literal("string", tok.value)
        if tok.kind == "BOOL_LIT":
            self.pos += 1
            return Literal("bool", tok.value == "true")
        if tok.kind == "GRADE_LIT":
            self.pos += 1
            return Literal("grade", tok.value)
        if tok.kind == "KET_LIT":
            self.pos += 1
            return Literal("ket", tok.value)
        if tok.kind == "LPAREN":
            self.pos += 1
            e = self.parse_expr()
            self.expect("RPAREN")
            return e
        if tok.kind == "LBRACK":
            return self.parse_list_lit()
        if tok.kind == "LBRACE":
            return self.parse_record_lit()
        if tok.kind == "UPSILON":
            self.pos += 1
            parts = ["℧"]
            while self.match("DOT"):
                parts.append(self.expect("IDENT", "LEX", "EVIDENCE", "AUDIT", "TRACE").value)
            return PathExpr(tuple(parts))
        if tok.kind == "IDENT":
            ident = self.expect("IDENT").value
            if self.match("LPAREN"):
                args: List[Any] = []
                if self.peek().kind != "RPAREN":
                    while True:
                        args.append(self.parse_expr())
                        if not self.match("COMMA"):
                            break
                self.expect("RPAREN")
                return CallExpr(ident, tuple(args))
            parts = [ident]
            while self.match("DOT"):
                parts.append(self.expect("IDENT", "LEX", "EVIDENCE", "AUDIT", "TRACE").value)
            return PathExpr(tuple(parts))
        raise ParseError(f"Unexpected primary token {tok.kind} ({tok.value!r}) at {tok.line}:{tok.col}")

    def parse_list_lit(self) -> ListLit:
        self.expect("LBRACK")
        items: List[Any] = []
        if self.peek().kind != "RBRACK":
            while True:
                if self.peek().kind == "RBRACK":
                    break
                items.append(self.parse_expr())
                if not self.match("COMMA"):
                    break
        self.expect("RBRACK")
        return ListLit(tuple(items))

    def parse_record_lit(self) -> RecordLit:
        self.expect("LBRACE")
        fields: List[Tuple[str, Any]] = []
        if self.peek().kind != "RBRACE":
            while True:
                if self.peek().kind == "RBRACE":
                    break
                k = self.expect("IDENT", "LEX", "EVIDENCE", "AUDIT", "TRACE").value
                self.expect("COLON")
                v = self.parse_expr()
                fields.append((k, v))
                if not self.match("COMMA"):
                    break
        self.expect("RBRACE")
        return RecordLit(tuple(fields))


def parse(source: str) -> ConstructDecl:
    return Parser(tokenize(source)).parse_program()


# ---------------------------------------------------------------------------
# 4. Canonical Printer (ASCII & Unicode Round-Trip)
# ---------------------------------------------------------------------------

def emit(ast: ConstructDecl, unicode_mode: bool = True) -> str:
    kw_c = "℧" if unicode_mode else "construct"
    u_root = "℧" if unicode_mode else "U"
    op_bind = "≔" if unicode_mode else ":="
    op_emit = "⇾" if unicode_mode else "~>"
    op_maps = "↦" if unicode_mode else "=>"
    op_req = "⊢" if unicode_mode else "require"
    op_bot = "⊥" if unicode_mode else "BOTTOM"
    op_box = "□" if unicode_mode else "box"
    op_anc = "⚓" if unicode_mode else "anchor"
    op_map = {
        "->": "→" if unicode_mode else "->",
        "->s": "→ₛ" if unicode_mode else "->s",
        "||": "∨" if unicode_mode else "||",
        "&&": "∧" if unicode_mode else "&&",
        "(+)": "⨁" if unicode_mode else "(+)",
        "compose": "∘" if unicode_mode else "compose",
    }

    def fmt_expr(e: Any) -> str:
        if isinstance(e, Literal):
            if e.kind == "bool":
                return "true" if e.value else "false"
            if e.kind == "string":
                escaped = e.value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
                return f'"{escaped}"'
            if e.kind == "grade":
                return f"Grade::{e.value}"
            if e.kind == "ket":
                return f"|{e.value}⟩" if unicode_mode else f"|{e.value}>"
            return str(e.value)
        if isinstance(e, PathExpr):
            parts = list(e.parts)
            if parts[0] == "℧":
                parts[0] = u_root
            return ".".join(parts)
        if isinstance(e, CallExpr):
            return f"{e.name}({', '.join(fmt_expr(a) for a in e.args)})"
        if isinstance(e, ListLit):
            return "[" + ", ".join(fmt_expr(x) for x in e.items) + "]"
        if isinstance(e, RecordLit):
            return "{ " + ", ".join(f"{k}: {fmt_expr(v)}" for k, v in e.fields) + " }"
        if isinstance(e, UnaryOp):
            neg = "¬" if unicode_mode else "!"
            if e.op == "-":
                return f"-({fmt_expr(e.operand)})"
            return f"{neg}({fmt_expr(e.operand)})"
        if isinstance(e, BinOp):
            op = op_map.get(e.op, e.op)
            return f"({fmt_expr(e.left)} {op} {fmt_expr(e.right)})"
        if isinstance(e, BoxExpr):
            fuel_s = f", fuel {e.fuel}" if e.fuel is not None else ""
            wick_s = f", wick {e.wick}" if e.wick is not None else ""
            return f"{op_box}({fmt_expr(e.expr)}, {op_anc}({fmt_expr(e.anchor)}){fuel_s}{wick_s})"
        raise TypeError(f"Unknown expr: {e!r}")

    def fmt_stmt(s: Any, indent: str = "        ") -> List[str]:
        if isinstance(s, LetStmt):
            return [f"{indent}{s.name} {op_bind} {fmt_expr(s.expr)};"]
        if isinstance(s, EmitStmt):
            parts = list(s.target_path)
            if parts[0] == "℧":
                parts[0] = u_root
            return [f"{indent}{'.'.join(parts)} {op_emit} {fmt_expr(s.expr)};"]
        if isinstance(s, RequireStmt):
            err_s = ""
            if s.error is not None:
                msg = f', "{s.error.message}"' if s.error.message else ""
                err_s = f" else {op_bot}({s.error.code}{msg})"
            return [f"{indent}{op_req} {fmt_expr(s.cond)}{err_s};"]
        if isinstance(s, ReturnStmt):
            return [f"{indent}return {fmt_expr(s.expr)};"]
        if isinstance(s, DefaultScopeStmt):
            lines = [f"{indent}default_scope {s.target} {{"]
            for br in s.branches:
                if br.exception_of:
                    base_part = f' base "{br.label}"' if br.label else ""
                    head = f'exception "{br.exception_of}"{base_part}'
                else:
                    head = f'base "{br.label}"'
                lines.append(f"{indent}    {head} when {fmt_expr(br.cond)} {op_maps} {fmt_expr(br.expr)};")
            lines.append(f"{indent}}}")
            return lines
        if isinstance(s, IfStmt):
            lines = [f"{indent}if {fmt_expr(s.cond)} {{"]
            for st in s.then_body:
                lines.extend(fmt_stmt(st, indent + "    "))
            if s.else_body:
                lines.append(f"{indent}}} else {{")
                for st in s.else_body:
                    lines.extend(fmt_stmt(st, indent + "    "))
            lines.append(f"{indent}}}")
            return lines
        raise TypeError(f"Unknown stmt: {s!r}")

    out: List[str] = [f'{kw_c} {ast.name} @ "{ast.version}" epoch {ast.epoch} {{']
    if ast.laws:
        for lw in ast.laws:
            r_esc = lw.ref.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            t_esc = lw.text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            out.append(f'    law "{r_esc}" : "{t_esc}";')
    if ast.strata:
        out.append("    strata {")
        for st in ast.strata:
            out.append(f"        {st.name}: {st.type_name} {st.mutability};")
        out.append("    }")
    for m in ast.modules:
        ps = ", ".join(f"{p.name}: {p.type_name}" for p in m.params)
        st_tag = f" stage {m.stage}" if m.stage is not None else ""
        out.append(f"    ::{m.name}({ps}) : {m.return_type}{st_tag} {op_maps} {{")
        for stmt in m.body:
            out.extend(fmt_stmt(stmt))
        out.append("    }")
    if ast.pipeline:
        out.append(f"    pipeline {{ {', '.join(ast.pipeline)} }}")
    out.append("}")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 5. Static Stratifier & Guarded-Recursion + Wick Analyzer
# ---------------------------------------------------------------------------

MAX_FUEL = 32
REQUIRED_STRATA = {"lex": "frozen", "evidence": "epistemic", "audit": "append_only", "trace": "trace"}


def verify_static_stability(ast: ConstructDecl) -> List[str]:
    """Validate all static DSL-stability invariants."""
    notes: List[str] = []

    strata_map = {s.name: s for s in ast.strata}
    for req_name, req_mut in REQUIRED_STRATA.items():
        if req_name not in strata_map:
            raise StaticStabilityError(f"Missing mandatory stratum '{req_name}'")
        if strata_map[req_name].mutability != req_mut:
            raise StaticStabilityError(
                f"Stratum '{req_name}' must have mutability '{req_mut}', got '{strata_map[req_name].mutability}'"
            )
    notes.append("STRATA_OK: 4 disjoint strata verified (lex=frozen)")

    module_names: Set[str] = set()
    for m in ast.modules:
        if m.name in module_names:
            raise StaticStabilityError(f"DUPLICATE_MODULE: '::{m.name}' defined more than once")
        module_names.add(m.name)
    for pname in ast.pipeline:
        if pname not in module_names:
            raise StaticStabilityError(f"UNKNOWN_PIPELINE_MODULE: '{pname}' not declared")
    notes.append(f"MODULES_OK: {len(ast.modules)} unique modules, pipeline valid")

    def check_expr(e: Any, current_mod: str, in_box: bool) -> None:
        if isinstance(e, (Literal, PathExpr)):
            return
        if isinstance(e, UnaryOp):
            check_expr(e.operand, current_mod, in_box)
            return
        if isinstance(e, BinOp):
            check_expr(e.left, current_mod, in_box)
            check_expr(e.right, current_mod, in_box)
            return
        if isinstance(e, ListLit):
            for x in e.items:
                check_expr(x, current_mod, in_box)
            return
        if isinstance(e, RecordLit):
            for _, v in e.fields:
                check_expr(v, current_mod, in_box)
            return
        if isinstance(e, BoxExpr):
            if e.fuel is None or e.fuel <= 0 or e.fuel > MAX_FUEL:
                raise StaticStabilityError(
                    f"STEP_BUDGET_INVALID in '{current_mod}': box(...) requires 1 <= fuel <= {MAX_FUEL}"
                )
            if e.wick is not None and e.wick <= 0.0:
                raise StaticStabilityError(
                    f"WICK_DAMPING_INVALID in '{current_mod}': wick parameter tau must be > 0.0"
                )
            check_expr(e.expr, current_mod, True)
            check_expr(e.anchor, current_mod, False)
            return
        if isinstance(e, CallExpr):
            is_self_ref = (e.name == current_mod) or (e.name in ("eval", "self_eval", "apply_axioms_to_self"))
            if is_self_ref and not in_box:
                raise StaticStabilityError(
                    f"UNGUARDED_SELF_REFERENCE: unguarded self-reference '{e.name}(...)' in '{current_mod}' without box(..., anchor(...), fuel N)"
                )
            for a in e.args:
                check_expr(a, current_mod, in_box)
            return

    def check_stmts(stmts: Tuple[Any, ...], current_mod: str) -> None:
        for s in stmts:
            if isinstance(s, LetStmt):
                check_expr(s.expr, current_mod, False)
            elif isinstance(s, EmitStmt):
                if len(s.target_path) >= 2 and s.target_path[1] in ("lex", "modules"):
                    raise StaticStabilityError(
                        f"EPOCH_FREEZE_VIOLATION: cannot mutate '{'.'.join(s.target_path)}' during epoch {ast.epoch}"
                    )
                check_expr(s.expr, current_mod, False)
            elif isinstance(s, RequireStmt):
                check_expr(s.cond, current_mod, False)
            elif isinstance(s, ReturnStmt):
                check_expr(s.expr, current_mod, False)
            elif isinstance(s, DefaultScopeStmt):
                for br in s.branches:
                    check_expr(br.cond, current_mod, False)
                    check_expr(br.expr, current_mod, False)
            elif isinstance(s, IfStmt):
                check_expr(s.cond, current_mod, False)
                check_stmts(s.then_body, current_mod)
                check_stmts(s.else_body, current_mod)

    for m in ast.modules:
        check_stmts(m.body, m.name)
    notes.append("EPOCH_FREEZE_OK: 0 writes to ℧.lex / ℧.modules")
    notes.append("GUARDED_RECURSION_OK: all recursive/self-referential expressions step-guarded & grounded")
    return notes


# ---------------------------------------------------------------------------
# 6. Deterministic Reference Evaluator (Quantum Cognition + p2.8-FACRM)
# ---------------------------------------------------------------------------

GRADE_CREDIBILITY = {"A": 1.0, "B": 0.8, "C": 0.6, "D": 0.4, "E": 0.2}


def _grade_of(wert: Any) -> Any:
    """Grade-Buchstabe aus dem, was in `℧.evidence` steht.

    Zwei Schreibweisen sind im Umlauf, und keine ist falsch:

        Grade::B   das Literal des Dialekts (`Literal("grade", "B")` -> "B")
        "B"        ein Python-String, wie ihn `examples/gutachten.py` und die
                   Szenariotreiber in den Kontext legen

    Die Funktion schneidet das Praefix ab, damit `min_grade_ok` und
    `grade_credibility` beide Formen verstehen. Der Fund: `--nachweis
    claim_grade=Grade::A` wurde als `"Grade::A"` uebergeben, fand sich nicht
    in `("A","B","C","D")` und galt deshalb als `Grade::E` — also als
    unzureichend. Ein Aufrufer konnte ueber die CLI **keinen** Grade setzen
    ausser dem unbrauchbarsten.
    """
    if isinstance(wert, str) and wert.startswith("Grade::"):
        return wert.split("::", 1)[1]
    return wert


def _wahr(wert: Any) -> bool:
    """Wahrheitswert fuer `⊢` — strenger als `bool()`.

    `bool("Grade::E")` ist `True`, weil der String nicht leer ist. Damit galt
    jeder beliebige Nachweis-String als gefuehrt: `--nachweis
    regelungswirkung=Grade::E` liess die Stufe tragen, obwohl `Grade::E`
    gerade „keine ausreichende Grundlage" heisst. Dieselbe Falle haette jeden
    Tippfehler in einen erfuellten Nachweis verwandelt.

    Regel: wahr sind `True` und Grade A–D (die Schwelle von `min_grade_ok`).
    `False`, `None`, die leere Zeichenkette und alles andere tragen nicht.
    Ein Datum oder eine Zahl als Nachweis ist im Dialekt nicht vorgesehen;
    wer es braucht, vergleicht es (`<`, `>`), statt es als Wahrheit zu lesen.
    """
    if isinstance(wert, bool):
        return wert
    if isinstance(wert, (int, float)):
        return bool(wert)
    if isinstance(wert, str):
        g = _grade_of(wert)
        return g in GRADE_CREDIBILITY and g in ("A", "B", "C", "D")
    return wert is not None
FACRM_SCAN_MODES = ("PremiseScan", "InferenceScan", "EvidenceScan", "DiscourseScan")
EPSILON_KEYS = (
    "superpose",
    "metamorphose",
    "recursive_judge",
    "invariance",
    "embedded",
    "fallacy",
)


class SuperposeValue(Tuple[Tuple[float, Any], ...]):
    """Quantum-Cognition Type-A superposition / weighted normative balancing."""


def evaluate(ast: ConstructDecl, initial_context: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically execute the construct's pipeline after static verification."""
    verify_static_stability(ast)
    mod_map = {m.name: m for m in ast.modules}

    state: Dict[str, Any] = {
        "lex": dict(initial_context.get("lex", {})),
        "evidence": dict(initial_context.get("evidence", {})),
        "audit": dict(initial_context.get("audit", {"gamma_max": 0, "flags": []})),
        "trace": dict(initial_context.get("trace", {"lambda": False, "phi": True, "psi": 0.0, "eps": {}})),
    }
    if ast.laws:
        state["trace"]["laws"] = [{"ref": lw.ref, "text": lw.text} for lw in ast.laws]

    def eval_expr(e: Any, env: Dict[str, Any], fuel_budget: int = MAX_FUEL) -> Any:
        if isinstance(e, Literal):
            return e.value
        if isinstance(e, PathExpr):
            parts = e.parts
            # A missing evidence fact is a defined outcome, not a crash. Generated
            # modules (corpus/compile_norm_rules.py) reference facts that a caller
            # may not have supplied; a Python KeyError there would surface as an
            # untraceable failure instead of the ⊥ code the module declares.
            if parts[0] == "℧":
                cur: Any = state
                for depth, p in enumerate(parts[1:], start=1):
                    if isinstance(cur, dict) and p not in cur:
                        if parts[1] == "evidence":
                            key = p
                            return env.get("evidence", {}).get(key, False)
                        raise EvaluationError(
                            f"BOTTOM(UNKNOWN_PATH, '{'.'.join(parts)}' fehlt im Zustand)"
                        )
                    cur = cur[p]
                return cur
            if parts[0] not in env:
                raise EvaluationError(f"BOTTOM(UNKNOWN_PATH, '{parts[0]}' fehlt im Kontext)")
            cur = env[parts[0]]
            for p in parts[1:]:
                if not isinstance(cur, dict) or p not in cur:
                    raise EvaluationError(
                        f"BOTTOM(UNKNOWN_PATH, '{'.'.join(parts)}' fehlt im Kontext)"
                    )
                cur = cur[p]
            return cur
        if isinstance(e, ListLit):
            return [eval_expr(x, env, fuel_budget) for x in e.items]
        if isinstance(e, RecordLit):
            return {k: eval_expr(v, env, fuel_budget) for k, v in e.fields}
        if isinstance(e, UnaryOp):
            inner = eval_expr(e.operand, env, fuel_budget)
            if e.op == "-":
                if isinstance(inner, MoneyValue):
                    return -inner
                if isinstance(inner, bool) or not isinstance(inner, (int, float, Decimal)):
                    raise EvaluationError("BOTTOM(TYPE_MISMATCH: unary minus requires Money or numeric operand)")
                return -inner
            return not bool(inner)
        if isinstance(e, BinOp):
            l = eval_expr(e.left, env, fuel_budget)
            r = eval_expr(e.right, env, fuel_budget)
            if e.op == "&&":
                return bool(l) and bool(r)
            if e.op == "||":
                return bool(l) or bool(r)
            if e.op == "==":
                return l == r
            if e.op == "!=":
                return l != r
            if e.op == "<=":
                return l <= r
            if e.op == ">=":
                return l >= r
            if e.op == "<":
                return l < r
            if e.op == ">":
                return l > r
            if e.op == "+":
                return l + r
            if e.op == "-":
                return l - r
            if e.op == "*":
                return l * r
            if e.op == "/":
                return l / r
            if e.op == "(+)":
                l_items = list(l) if isinstance(l, SuperposeValue) else [(1.0, l)]
                r_items = list(r) if isinstance(r, SuperposeValue) else [(1.0, r)]
                return SuperposeValue(tuple(l_items + r_items))
            if e.op in ("->", "->s"):
                return (not bool(l)) or bool(r)
            raise EvaluationError(f"Unsupported binary operator {e.op}")
        if isinstance(e, BoxExpr):
            anchor_val = eval_expr(e.anchor, env, fuel_budget)
            if anchor_val is None or (isinstance(anchor_val, bool) and anchor_val is False):
                raise EvaluationError("BOTTOM(GROUNDING_ANCHOR_INVALID)")
            budget = min(fuel_budget, e.fuel or 1)
            if budget <= 0:
                return anchor_val

            # Wick-rotated contraction damping: z_{k+1} = z_anchor + exp(-tau) * (f(z_k) - z_anchor)
            if e.wick is not None:
                damping = math.exp(-e.wick)
                if not isinstance(anchor_val, (int, float)) or isinstance(anchor_val, bool):
                    raise EvaluationError("BOTTOM(GROUNDING_ANCHOR_INVALID, 'wick requires numeric anchor')")
                # Seed initial offset state so oscillating functions are contracted toward anchor
                z = float(env.get("init_state", anchor_val + 1.0))
                delta = 0.0
                for step in range(1, budget + 1):
                    raw_next = float(eval_expr(e.expr, {**env, "self_prev": z}, budget - 1))
                    z_next = float(anchor_val) + damping * (raw_next - float(anchor_val))
                    delta = abs(z_next - z)
                    z = z_next
                    if delta < 1e-6:
                        break
                state["trace"]["wick_last_delta"] = round(delta, 8)
                state["trace"]["wick_converged"] = delta < 0.05
                return round(z, 8)

            last = anchor_val
            for _ in range(budget):
                nxt = eval_expr(e.expr, {**env, "self_prev": last}, budget - 1)
                if nxt == last:
                    return nxt
                last = nxt
            return last
        if isinstance(e, CallExpr):
            if e.name == "eval":
                return bool(eval_expr(e.args[0], env, fuel_budget))
            if e.name == "min_grade_ok":
                return _grade_of(eval_expr(e.args[0], env, fuel_budget)) in ("A", "B", "C", "D")
            if e.name == "grade_credibility":
                g = _grade_of(eval_expr(e.args[0], env, fuel_budget))
                if g not in GRADE_CREDIBILITY:
                    raise EvaluationError(f"Unknown grade {g!r}")
                return GRADE_CREDIBILITY[g]
            if e.name == "born_prob":
                re = float(eval_expr(e.args[0], env, fuel_budget))
                im = float(eval_expr(e.args[1], env, fuel_budget))
                return re * re + im * im
            if e.name == "q_amp":
                re = float(eval_expr(e.args[0], env, fuel_budget))
                im = float(eval_expr(e.args[1], env, fuel_budget))
                val = eval_expr(e.args[2], env, fuel_budget)
                return SuperposeValue(((re * re + im * im, val),))
            if e.name == "weighted":
                w = float(eval_expr(e.args[0], env, fuel_budget))
                val = eval_expr(e.args[1], env, fuel_budget)
                return SuperposeValue(((w, val),))
            if e.name in ("select_ruling", "collapse_argmax"):
                sup = eval_expr(e.args[0], env, fuel_budget)
                if isinstance(sup, SuperposeValue):
                    return max(sup, key=lambda pair: pair[0])[1]
                return sup
            if e.name == "classify_superpose":
                mode = eval_expr(e.args[0], env, fuel_budget)
                if mode != "Type_A":
                    raise EvaluationError("BOTTOM(TYPE_B_ARTIFACT_REJECTED)")
                return "Type_A"
            if e.name == "scan_fallacies":
                flags = eval_expr(e.args[0], env, fuel_budget)
                max_sev = max((int(f.get("severity", 0)) for f in flags if not f.get("mitigated", False)), default=0)
                return {
                    "modes_checked": list(FACRM_SCAN_MODES),
                    "flag_count": len(flags),
                    "gamma_max": max_sev,
                }
            if e.name == "consensus_score":
                cred = float(eval_expr(e.args[0], env, fuel_budget))
                psi = float(eval_expr(e.args[1], env, fuel_budget))
                phi_ok = bool(eval_expr(e.args[2], env, fuel_budget))
                gamma_pen = float(eval_expr(e.args[3], env, fuel_budget))
                phi_bonus = 0.15 if phi_ok else 0.0
                return round(cred * psi + phi_bonus - gamma_pen, 6)
            if e.name == "heterological_check":
                self_falsifiable = bool(eval_expr(e.args[0], env, fuel_budget))
                burden_met = bool(eval_expr(e.args[1], env, fuel_budget))
                steelman_applied = bool(eval_expr(e.args[2], env, fuel_budget))
                passed = self_falsifiable and burden_met and steelman_applied
                return {
                    "pass": passed,
                    "self_falsifiable": self_falsifiable,
                    "burden_met": burden_met,
                    "steelman_applied": steelman_applied,
                }
            if e.name == "compute_epsilon":
                raw = eval_expr(e.args[0], env, fuel_budget)
                comps = {k: float(raw.get(k, 1.0)) for k in EPSILON_KEYS}
                eps_mean = round(sum(comps.values()) / len(EPSILON_KEYS), 6)
                warnings = [k for k, v in comps.items() if v > 0.5]
                return {"components": comps, "eps_mean": eps_mean, "post_hoc_warnings": warnings}
            if e.name == "money":
                amt = eval_expr(e.args[0], env, fuel_budget)
                cur = eval_expr(e.args[1], env, fuel_budget) if len(e.args) > 1 else "EUR"
                return MoneyValue.from_amount(amt, str(cur))
            if e.name == "cents":
                c = eval_expr(e.args[0], env, fuel_budget)
                cur = eval_expr(e.args[1], env, fuel_budget) if len(e.args) > 1 else "EUR"
                return MoneyValue(int(c), str(cur).upper())
            if e.name == "date":
                return DateValue.parse_iso(str(eval_expr(e.args[0], env, fuel_budget)))
            if e.name == "days":
                return DurationValue(days=int(eval_expr(e.args[0], env, fuel_budget)))
            if e.name == "months":
                return DurationValue(months=int(eval_expr(e.args[0], env, fuel_budget)))
            if e.name == "years":
                return DurationValue(years=int(eval_expr(e.args[0], env, fuel_budget)))
            if e.name == "hours":
                return DurationValue(hours=int(eval_expr(e.args[0], env, fuel_budget)))
            if e.name == "date_diff_days":
                d1 = eval_expr(e.args[0], env, fuel_budget)
                d2 = eval_expr(e.args[1], env, fuel_budget)
                if not isinstance(d1, DateValue) or not isinstance(d2, DateValue):
                    raise EvaluationError("BOTTOM(TYPE_MISMATCH: date_diff_days requires two Date values)")
                return (d1.value - d2.value).days
            if e.name == "statutory_deadline":
                ev = eval_expr(e.args[0], env, fuel_budget)
                if isinstance(ev, str):
                    ev = DateValue.parse_iso(ev)
                dur = eval_expr(e.args[1], env, fuel_budget)
                if not isinstance(dur, DurationValue):
                    raise EvaluationError("BOTTOM(TYPE_MISMATCH: statutory_deadline requires a Duration)")
                begin = bool(eval_expr(e.args[2], env, fuel_budget)) if len(e.args) > 2 else False
                extend = bool(eval_expr(e.args[3], env, fuel_budget)) if len(e.args) > 3 else True
                return statutory_deadline(ev, dur, begin_frist=begin, extend_to_next_workday=extend)
            if e.name == "is_workday":
                dv = eval_expr(e.args[0], env, fuel_budget)
                if isinstance(dv, str):
                    dv = DateValue.parse_iso(dv)
                if not isinstance(dv, DateValue):
                    raise EvaluationError("BOTTOM(TYPE_MISMATCH: is_workday requires a Date)")
                return dv.value.weekday() < 5 and dv.value not in german_nationwide_holidays(dv.value.year)
            if e.name == "sum_money":
                items = eval_expr(e.args[0], env, fuel_budget)
                cur = str(eval_expr(e.args[1], env, fuel_budget)) if len(e.args) > 1 else "EUR"
                return sum_money(items, cur)
            if e.name == "len":
                return len(eval_expr(e.args[0], env, fuel_budget))
            if e.name == "any_true":
                return any(bool(x) for x in eval_expr(e.args[0], env, fuel_budget))
            if e.name == "all_true":
                return all(bool(x) for x in eval_expr(e.args[0], env, fuel_budget))
            if e.name == "contains":
                hay = eval_expr(e.args[0], env, fuel_budget)
                needle = eval_expr(e.args[1], env, fuel_budget)
                return needle in hay
            if e.name == "get_or":
                mapping = eval_expr(e.args[0], env, fuel_budget)
                key = eval_expr(e.args[1], env, fuel_budget)
                fallback = eval_expr(e.args[2], env, fuel_budget)
                return mapping.get(key, fallback) if isinstance(mapping, dict) else fallback
            if e.name == "bgb_187_deadline":
                ev = eval_expr(e.args[0], env, fuel_budget)
                if isinstance(ev, str):
                    ev = DateValue.parse_iso(ev)
                if len(e.args) > 1 and isinstance(eval_expr(e.args[1], env, fuel_budget), DurationValue):
                    dur = eval_expr(e.args[1], env, fuel_budget)
                    adj = bool(eval_expr(e.args[2], env, fuel_budget)) if len(e.args) > 2 else True
                    return statutory_deadline(ev, dur, begin_frist=False, extend_to_next_workday=adj)
                dur_days = int(eval_expr(e.args[1], env, fuel_budget))
                adj = bool(eval_expr(e.args[2], env, fuel_budget)) if len(e.args) > 2 else True
                return statutory_deadline(
                    ev,
                    DurationValue(days=dur_days),
                    begin_frist=False,
                    extend_to_next_workday=adj,
                )
            if e.name == "within_hours":
                t0 = dt.datetime.fromisoformat(str(eval_expr(e.args[0], env, fuel_budget)))
                t1 = dt.datetime.fromisoformat(str(eval_expr(e.args[1], env, fuel_budget)))
                limit_h = float(eval_expr(e.args[2], env, fuel_budget))
                diff_h = (t1 - t0).total_seconds() / 3600.0
                return 0.0 <= diff_h <= limit_h
            if e.name == "distinguish_precedent":
                p_facts = set(eval_expr(e.args[0], env, fuel_budget))
                c_facts = set(eval_expr(e.args[1], env, fuel_budget))
                missing = sorted(p_facts - c_facts)
                novel = sorted(c_facts - p_facts)
                return {
                    "direct_binding": len(missing) == 0,
                    "shared_facts": sorted(p_facts & c_facts),
                    "distinguishing_missing": missing,
                    "distinguishing_novel": novel,
                }
            if e.name == "overrule_proposal":
                old_id = str(eval_expr(e.args[0], env, fuel_budget))
                reason = str(eval_expr(e.args[1], env, fuel_budget))
                target_epoch = int(eval_expr(e.args[2], env, fuel_budget)) if len(e.args) > 2 else ast.epoch + 1
                if target_epoch <= ast.epoch:
                    raise EvaluationError("BOTTOM(EPOCH_FREEZE_VIOLATION: overrule requires future epoch)")
                return {
                    "old_precedent_id": old_id,
                    "reason": reason,
                    "target_epoch": target_epoch,
                    "prospective_only": True,
                }
            if e.name in mod_map:
                if fuel_budget <= 0:
                    raise EvaluationError(f"BOTTOM(STEP_BUDGET_EXHAUSTED, '{e.name}')")
                m = mod_map[e.name]
                arg_vals = [eval_expr(a, env, fuel_budget - 1) for a in e.args]
                return run_module(m, arg_vals, fuel_budget - 1)
            raise EvaluationError(f"Unknown function '{e.name}'")
        raise EvaluationError(f"Unhandled expr: {e!r}")

    def run_stmts(stmts: Tuple[Any, ...], env: Dict[str, Any], fuel_budget: int) -> Tuple[bool, Any]:
        for s in stmts:
            if isinstance(s, LetStmt):
                env[s.name] = eval_expr(s.expr, env, fuel_budget)
            elif isinstance(s, EmitStmt):
                val = eval_expr(s.expr, env, fuel_budget)
                cur = state
                for p in s.target_path[1:-1]:
                    cur = cur.setdefault(p, {})
                cur[s.target_path[-1]] = val
            elif isinstance(s, RequireStmt):
                ok = _wahr(eval_expr(s.cond, env, fuel_budget))
                if not ok:
                    code = s.error.code if s.error else "REQUIRE_FAILED"
                    msg = f": {s.error.message}" if (s.error and s.error.message) else ""
                    raise EvaluationError(f"BOTTOM({code}{msg})")
            elif isinstance(s, DefaultScopeStmt):
                active = [br for br in s.branches if bool(eval_expr(br.cond, env, fuel_budget))]
                if not active:
                    raise EvaluationError(f"BOTTOM(DEFAULT_GAP: no active branch for '{s.target}')")
                # Catalan priority: an active exception beats its base *whether or
                # not the base is itself active*. Deriving `overridden` from the
                # active branches only (the earlier behaviour) meant a base whose
                # condition happened to hold survived alongside its exception and
                # the scope died with DEFAULT_CONFLICT. An exception without a
                # `base <label>` overrides every default branch of the scope.
                active_exceptions = [br for br in active if br.exception_of]
                overridden = {br.exception_of for br in active_exceptions if br.label}
                # An active exception outranks its base; `exception "l" when …`
                # without `base <label>` is the wildcard form and outranks every
                # default branch of the scope.
                wildcard = any(not br.label for br in active_exceptions)
                if wildcard:
                    survivors = [br for br in active_exceptions if not br.label]
                elif active_exceptions:
                    survivors = active_exceptions
                else:
                    survivors = [
                        br for br in active
                        if not br.exception_of and br.label not in overridden
                    ]
                if len(survivors) > 1:
                    # An exception that names no base cannot silently win over a
                    # sibling exception: that would be an ordering guess.
                    raise EvaluationError(
                        f"BOTTOM(DEFAULT_CONFLICT: {len(survivors)} unprioritized branches for '{s.target}')"
                    )
                win = survivors[0]
                chosen_val = eval_expr(win.expr, env, fuel_budget)
                env[s.target] = chosen_val
                state["trace"][f"default_{s.target}"] = {
                    "winner_label": win.label or win.exception_of or "anonymous",
                    "overridden_labels": sorted(overridden),
                    "value": str(chosen_val) if isinstance(chosen_val, (MoneyValue, DateValue)) else chosen_val,
                }
            elif isinstance(s, IfStmt):
                if bool(eval_expr(s.cond, env, fuel_budget)):
                    ret, val = run_stmts(s.then_body, env, fuel_budget)
                    if ret:
                        return True, val
                elif s.else_body:
                    ret, val = run_stmts(s.else_body, env, fuel_budget)
                    if ret:
                        return True, val
            elif isinstance(s, ReturnStmt):
                return True, eval_expr(s.expr, env, fuel_budget)
        return False, None

    def run_module(m: ModuleDecl, args: List[Any], fuel_budget: int = MAX_FUEL) -> Any:
        if len(args) != len(m.params):
            raise EvaluationError(f"Arity mismatch in '{m.name}': expected {len(m.params)}, got {len(args)}")
        env: Dict[str, Any] = {p.name: v for p, v in zip(m.params, args)}
        _, ret = run_stmts(m.body, env, fuel_budget)
        return ret

    results: Dict[str, Any] = {}
    for pname in ast.pipeline:
        m = mod_map[pname]
        if len(m.params) == 0:
            results[pname] = run_module(m, [])

    return {"state": state, "results": results}
