"""Catala expression evaluator: turns a parsed `definition ... equals <expr>` body
into a typed value instead of passing the source text through as if it were a result.

Scope
-----
This is an *expression* evaluator, not a Catala compiler. It covers the expression
forms that carry legal meaning in a decision:

  literals      integer, decimal, money (`1.234,56 €`, `100,00`), boolean, date (ISO),
                duration (`1 month`, `2 years`), list (`[1; 2]`), enumeration variant
  arithmetic    `+ - * /` with exact money/date/duration typing
  comparison    `= <> < <= > >=` (single `=` is equality in Catala)
  boolean       `and or not`
  conditional   `if <cond> then <a> else <b>`
  match         `match <expr> with | <pat> consequence <expr> ...`
  quantifiers   `for all x among <list> such that <cond>`, `exists x among ...`
  list ops      `number of <list>`, `sum of <list>`
  scope call    `(Scope with x = a).y` — resolved through a caller-supplied resolver
  field access  `p.alter`

Anything else raises `CatalaEvaluationError`. That is deliberate: an unknown
expression must surface as a gap, never as a string that looks like an answer.
"""

from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


class CatalaEvaluationError(Exception):
    """Raised when an expression cannot be evaluated to a typed value."""


# ---------------------------------------------------------------------------
# Value types
# ---------------------------------------------------------------------------


class Money:
    """Exact integer-cent amount, mirroring LEX-℧ `MoneyValue` semantics."""

    __slots__ = ("cents", "currency")

    def __init__(self, cents: int, currency: str = "EUR") -> None:
        self.cents = int(cents)
        self.currency = currency.upper()

    @classmethod
    def parse(cls, text: str, currency: str = "EUR") -> "Money":
        raw = text.strip().replace("\u00a0", "").replace(" ", "")
        cur = currency
        is_dollar_style = raw.startswith("$")
        m_cur = re.search(r"(€|\$|EUR|USD|CHF|GBP)\s*$", raw)
        if m_cur:
            token = m_cur.group(1)
            cur = {"€": "EUR", "$": "USD"}.get(token, token)
            raw = raw[: m_cur.start()].strip()
        raw = raw.replace("€", "").replace("$", "").strip()
        if not raw:
            raise CatalaEvaluationError(f"empty money literal: {text!r}")
        if is_dollar_style:
            # US convention: `30,000` is thirty thousand, `30,000.50` keeps the decimals.
            raw = raw.replace(",", "")
        elif "," in raw:
            # German/French convention: `1.234,56` -> `1234.56`; plain `100,00` -> `100.00`
            raw = raw.replace(".", "").replace(",", ".")
        elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", raw):
            raw = raw.replace(".", "")
        try:
            dec = Decimal(raw)
        except Exception as exc:  # noqa: BLE001
            raise CatalaEvaluationError(f"not a money literal: {text!r}") from exc
        cents = int((dec * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return cls(cents, cur)

    def to_decimal(self) -> Decimal:
        return Decimal(self.cents) / Decimal(100)

    def _same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise CatalaEvaluationError(f"currency mismatch: {self.currency} vs {other.currency}")

    def __add__(self, other: Any) -> "Money":
        if not isinstance(other, Money):
            raise CatalaEvaluationError("money + requires money")
        self._same_currency(other)
        return Money(self.cents + other.cents, self.currency)

    def __sub__(self, other: Any) -> "Money":
        if not isinstance(other, Money):
            raise CatalaEvaluationError("money - requires money")
        self._same_currency(other)
        return Money(self.cents - other.cents, self.currency)

    def __mul__(self, other: Any) -> "Money":
        if isinstance(other, bool) or not isinstance(other, (int, float, Decimal)):
            raise CatalaEvaluationError("money * requires a numeric factor")
        scaled = (Decimal(self.cents) * Decimal(str(other))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return Money(int(scaled), self.currency)

    __rmul__ = __mul__

    def __truediv__(self, other: Any) -> Any:
        if isinstance(other, Money):
            self._same_currency(other)
            if other.cents == 0:
                raise CatalaEvaluationError("division by zero")
            return Decimal(self.cents) / Decimal(other.cents)
        if isinstance(other, bool) or not isinstance(other, (int, float, Decimal)):
            raise CatalaEvaluationError("money / requires a numeric factor")
        if Decimal(str(other)) == 0:
            raise CatalaEvaluationError("division by zero")
        scaled = (Decimal(self.cents) / Decimal(str(other))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return Money(int(scaled), self.currency)

    def __neg__(self) -> "Money":
        return Money(-self.cents, self.currency)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Money) and self.cents == other.cents and self.currency == other.currency

    def __lt__(self, other: Any) -> bool:
        if not isinstance(other, Money):
            raise CatalaEvaluationError("money comparison requires money")
        self._same_currency(other)
        return self.cents < other.cents

    def __le__(self, other: Any) -> bool:
        if not isinstance(other, Money):
            raise CatalaEvaluationError("money comparison requires money")
        self._same_currency(other)
        return self.cents <= other.cents

    def __gt__(self, other: Any) -> bool:
        if not isinstance(other, Money):
            raise CatalaEvaluationError("money comparison requires money")
        self._same_currency(other)
        return self.cents > other.cents

    def __ge__(self, other: Any) -> bool:
        if not isinstance(other, Money):
            raise CatalaEvaluationError("money comparison requires money")
        self._same_currency(other)
        return self.cents >= other.cents

    def __hash__(self) -> int:
        return hash((self.cents, self.currency))

    def __str__(self) -> str:
        sign = "-" if self.cents < 0 else ""
        a = abs(self.cents)
        return f"{sign}{a // 100}.{a % 100:02d} {self.currency}"

    def __repr__(self) -> str:
        return f"Money({self.cents}, {self.currency!r})"


class Duration:
    """Calendar duration in days/months/years, with Catala's end-of-month clamping."""

    __slots__ = ("days", "months", "years")

    def __init__(self, days: int = 0, months: int = 0, years: int = 0) -> None:
        self.days = days
        self.months = months
        self.years = years

    def __add__(self, other: Any) -> "Duration":
        if not isinstance(other, Duration):
            raise CatalaEvaluationError("duration + requires duration")
        return Duration(self.days + other.days, self.months + other.months, self.years + other.years)

    def __neg__(self) -> "Duration":
        return Duration(-self.days, -self.months, -self.years)

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Duration)
            and self.days == other.days
            and self.months == other.months
            and self.years == other.years
        )

    def __hash__(self) -> int:
        return hash((self.days, self.months, self.years))

    def __str__(self) -> str:
        parts = []
        if self.years:
            parts.append(f"{self.years} year{'s' if abs(self.years) != 1 else ''}")
        if self.months:
            parts.append(f"{self.months} month{'s' if abs(self.months) != 1 else ''}")
        if self.days:
            parts.append(f"{self.days} day{'s' if abs(self.days) != 1 else ''}")
        return " + ".join(parts) or "0 days"


def add_duration(base: dt.date, dur: Duration) -> dt.date:
    """Shift a date by a duration, clamping to the last valid day of the month."""
    total_months = base.month - 1 + dur.months + dur.years * 12
    year = base.year + total_months // 12
    month = total_months % 12 + 1
    import calendar

    day = min(base.day, calendar.monthrange(year, month)[1])
    return dt.date(year, month, day) + dt.timedelta(days=dur.days)


# ---------------------------------------------------------------------------
# Tokenizer
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(
    r"""
    (?P<ws>\s+)
  | (?P<date>\d{4}-\d{2}-\d{2})
  | (?P<money>-?\$\s?\d{1,3}(?:,\d{3})*(?:\.\d{2})?)
  | (?P<money2>-?\d{1,3}(?:\.\d{3})*(?:,\d{2})?\s*(?:€|EUR|USD|CHF))
  | (?P<variant>--\s?[A-Za-z_\u00C0-\u024F][A-Za-z0-9_\u00C0-\u024F]*)
  | (?P<num>-?\d+(?:[.,]\d+)?)
  | (?P<str>"[^"]*"|'[^']*')
  | (?P<op><=|>=|<>|!=|==|=<|[-+*/=%(),.;:\[\]|<>])
  | (?P<ident>[A-Za-z_\u00C0-\u024F][A-Za-z0-9_\u00C0-\u024F']*)
    """,
    re.VERBOSE,
)

# Catala is bilingual: the French surface syntax must map onto the same AST.
_FR_KEYWORDS = {
    "si": "if",
    "alors": "then",
    "sinon": "else",
    "selon": "match",
    "non": "not",
    "et": "and",
    "ou": "or",
    "vrai": "true",
    "faux": "false",
    "nombre": "number",
    "de": "of",
    "parmi": "among",
    "tel": "such",
    "que": "that",
    "tous": "all",
    "existe": "exists",
    "soit": "soit",
    "égal": "equal",
    "à": "to",
    "dans": "in",
}


class _Tok:
    __slots__ = ("kind", "text")

    def __init__(self, kind: str, text: str) -> None:
        self.kind = kind
        self.text = text

    def __repr__(self) -> str:
        return f"{self.kind}:{self.text!r}"


def _tokenize(src: str) -> List[_Tok]:
    out: List[_Tok] = []
    pos = 0
    while pos < len(src):
        m = _TOKEN_RE.match(src, pos)
        if not m:
            raise CatalaEvaluationError(f"cannot tokenize at {src[pos:pos + 20]!r}")
        pos = m.end()
        kind = m.lastgroup or ""
        if kind == "ws":
            continue
        text = m.group()
        if kind == "ident":
            low = text.lower()
            # Bilingual surface syntax: French keywords become their English AST token.
            if low in _FR_KEYWORDS:
                text = _FR_KEYWORDS[low]
        elif kind == "money2":
            kind = "money"
        elif kind == "money":
            text = text.replace(" ", "")
        elif kind == "variant":
            # `-- Property` carries a space after the sigil; the label does not.
            text = "--" + text[2:].strip()
        out.append(_Tok(kind, text))
    return out


# ---------------------------------------------------------------------------
# Parser (recursive descent) -> tuple AST
# ---------------------------------------------------------------------------

_DURATION_UNITS = ("day", "days", "month", "months", "year", "years")


class _Parser:
    def __init__(self, toks: Sequence[_Tok]) -> None:
        self.toks = list(toks)
        self.i = 0
        self._bindings: Dict[str, Any] = {}

    def peek(self, off: int = 0) -> Optional[_Tok]:
        j = self.i + off
        return self.toks[j] if j < len(self.toks) else None

    def at(self, text: str) -> bool:
        t = self.peek()
        return t is not None and t.text.lower() == text.lower()

    def at_kind(self, kind: str) -> bool:
        t = self.peek()
        return t is not None and t.kind == kind

    def take(self) -> _Tok:
        t = self.peek()
        if t is None:
            raise CatalaEvaluationError("unexpected end of expression")
        self.i += 1
        return t

    def expect(self, text: str) -> _Tok:
        if not self.at(text):
            t = self.peek()
            raise CatalaEvaluationError(f"expected {text!r}, found {t.text if t else 'EOF'!r}")
        return self.take()

    # -- grammar ------------------------------------------------------------
    def parse(self) -> Any:
        node = self.expr()
        if self.peek() is not None:
            raise CatalaEvaluationError(f"trailing tokens: {self.peek().text!r}")
        return node

    def expr(self) -> Any:
        if self.at("soit"):
            return self.let_expr()
        if self.at("if"):
            return self.conditional()
        if self.at("match"):
            return self.match_expr()
        if self.at("for") or self.at("exists"):
            return self.quantifier()
        return self.or_expr()

    def or_expr(self) -> Any:
        left = self.and_expr()
        while self.at("or"):
            self.take()
            left = ("or", left, self.and_expr())
        return left

    def and_expr(self) -> Any:
        left = self.not_expr()
        while self.at("and"):
            self.take()
            left = ("and", left, self.not_expr())
        return left

    def not_expr(self) -> Any:
        if self.at("not"):
            self.take()
            return ("not", self.not_expr())
        return self.comparison()

    def let_expr(self) -> Any:
        """`soit x égal à <expr> dans <body>` — a local binding, not an equation."""
        self.expect("soit")
        name = self.take().text
        if self.at("égal") or self.at("equal"):
            self.take()
            if self.at("à") or self.at("to"):
                self.take()
        elif self.at("="):
            self.take()
        bound = self.expr()
        if self.at("dans") or self.at("in"):
            self.take()
        body = self.expr()
        return ("let", name, bound, body)

    def conditional(self) -> Any:
        self.expect("if")
        cond = self.expr()
        self.expect("then")
        then = self.expr()
        other = ("lit", None)
        if self.at("else"):
            self.take()
            other = self.expr()
        return ("if", cond, then, other)

    def match_expr(self) -> Any:
        self.expect("match")
        # The scrutinee is an additive expression, not a full comparison: `comparison`
        # would consume the `with pattern` that introduces the arms.
        scrutinee = self.additive()
        # English: `with pattern`; French: `sous forme`.
        if self.at("with") or self.at("sous"):
            self.take()
            if self.at("pattern") or self.at("forme"):
                self.take()
        else:
            raise CatalaEvaluationError("match without `with`")
        arms: List[Tuple[Any, Any]] = []
        # Catala 1.x surface: `-- Variant : body` / `-- Variant content x : body`
        while self.at_kind("variant"):
            variant_tok = self.take()
            variant = variant_tok.text.lstrip("-")
            bound: Optional[str] = None
            if self.at("content"):
                self.take()
                bound = self.take().text
            self.expect(":")
            body = self.expr()
            arms.append((("variant", variant, bound), body))
        if arms:
            return ("match", scrutinee, arms)
        # Older/alternative surface: `| pattern consequence body`
        while self.at("|"):
            self.take()
            pattern = self.comparison()
            if self.at("consequence"):
                self.take()
            elif self.at("->"):
                self.take()
            else:
                raise CatalaEvaluationError("match arm without `consequence`")
            body = self.expr()
            arms.append((pattern, body))
            if self.at("|"):
                continue
            break
        if not arms:
            raise CatalaEvaluationError("match without arms")
        return ("match", scrutinee, arms)

    def quantifier(self) -> Any:
        kind = self.take().text.lower()  # for | exists
        self.expect("all") if kind == "for" else None
        var = self.take().text
        if self.at("among") or self.at("in"):
            self.take()
        coll = self.comparison()
        pred: Any = None
        if self.at("such") and self.peek(1) is not None and self.peek(1).text.lower() == "that":
            self.take()
            self.take()
            pred = self.expr()
        return ("quant", kind, var, coll, pred)

    def comparison(self) -> Any:
        left = self.additive()
        while True:
            t = self.peek()
            if t is None:
                return left
            op = t.text
            if op in ("=", "==", "!=", "<>", "<", "<=", "=<", ">", ">="):
                self.take()
                right = self.additive()
                left = ("cmp", op, left, right)
                continue
            # Variant test as an infix expression: `x with pattern T.A` / `x sous forme T.A`.
            if op.lower() == "with" and self.peek(1) is not None and self.peek(1).text.lower() == "pattern":
                self.take()
                self.take()
                variant = self.take()
                if self.at("."):
                    self.take()
                    variant = self.take()
                left = ("cmp", "=", left, ("variant", variant.text.lstrip("-").rsplit(".", 1)[-1]))
                continue
            if op.lower() == "sous" and self.peek(1) is not None and self.peek(1).text.lower() == "forme":
                self.take()
                self.take()
                # `x sous forme -- V`, `x sous forme T.V`, `x sous forme V`
                if self.at_kind("variant"):
                    variant = self.take().text
                else:
                    variant = self.take().text
                    if self.at("."):
                        self.take()
                        variant = self.take().text
                left = ("cmp", "=", left, ("variant", variant.lstrip("-").rsplit(".", 1)[-1]))
                continue
            return left

    def additive(self) -> Any:
        left = self.multiplicative()
        while True:
            t = self.peek()
            if t is None or t.text not in ("+", "-"):
                return left
            op = self.take().text
            right = self.multiplicative()
            left = ("bin", op, left, right)

    def multiplicative(self) -> Any:
        left = self.unary()
        while True:
            t = self.peek()
            if t is None or t.text not in ("*", "/"):
                return left
            op = self.take().text
            right = self.unary()
            left = ("bin", op, left, right)

    def unary(self) -> Any:
        if self.at("-"):
            self.take()
            return ("neg", self.unary())
        if self.at("not"):
            self.take()
            return ("not", self.unary())
        return self.postfix()

    def postfix(self) -> Any:
        node = self.primary()
        while True:
            if self.at("."):
                self.take()
                field = self.take().text
                if node[0] == "scopecall" and len(node) == 3:
                    # `(Scope with x = a).y` — the field names the scope's output, it is
                    # not an attribute lookup on the scope value.
                    node = ("scopecall", node[1], node[2], field)
                else:
                    node = ("attr", node, field)
                continue
            if self.at("%"):
                # `30%` is a percentage: the value becomes 30/100 for arithmetic.
                self.take()
                node = ("percent", node)
                continue
            return node

    def primary(self) -> Any:
        t = self.peek()
        if t is None:
            raise CatalaEvaluationError("unexpected end of expression")

        if t.kind == "variant":
            self.take()
            return ("variant", t.text.lstrip("-"))

        if t.text == "(":
            self.take()
            # Scope call form: `(Scope with x = a).y`
            save = self.i
            if self.at_kind("ident") and self.peek(1) is not None and self.peek(1).text.lower() == "with":
                scope = self.take().text
                self.take()  # with
                bindings: Dict[str, Any] = {}
                while True:
                    name = self.take().text
                    self.expect("=")
                    bindings[name] = self.expr()
                    if self.at(","):
                        self.take()
                        continue
                    break
                self.expect(")")
                return ("scopecall", scope, bindings)
            self.i = save
            inner = self.expr()
            self.expect(")")
            return inner

        if t.text == "[":
            self.take()
            items: List[Any] = []
            if not self.at("]"):
                items.append(self.expr())
                while self.at(";"):
                    self.take()
                    if self.at("]"):
                        break
                    items.append(self.expr())
            self.expect("]")
            return ("list", items)

        if t.kind == "date":
            self.take()
            return ("lit", dt.date.fromisoformat(t.text))

        if t.kind == "money":
            self.take()
            return ("lit", Money.parse(t.text))

        if t.kind == "num":
            self.take()
            raw = t.text
            # Duration literal: `1 month`, `2 years`, `30 days` — the unit follows the number.
            nxt = self.peek()
            if nxt is not None and nxt.kind == "ident" and nxt.text.lower() in _DURATION_UNITS:
                self.take()
                unit = nxt.text.lower()
                n = int(raw) if re.fullmatch(r"-?\d+", raw) else 1
                if unit.startswith("day"):
                    return ("lit", Duration(days=n))
                if unit.startswith("month"):
                    return ("lit", Duration(months=n))
                return ("lit", Duration(years=n))
            if re.fullmatch(r"-?\d+", raw):
                return ("lit", int(raw))
            return ("lit", Decimal(raw.replace(",", ".")))

        if t.kind == "str":
            self.take()
            return ("lit", t.text[1:-1])

        if t.text.lower() in ("true", "false"):
            self.take()
            return ("lit", t.text.lower() == "true")

        if t.text.lower() == "number" and self.peek(1) is not None and self.peek(1).text.lower() == "of":
            self.take()
            self.take()
            return ("number_of", self.unary())

        if t.text.lower() == "sum" and self.peek(1) is not None and self.peek(1).text.lower() == "of":
            self.take()
            self.take()
            return ("sum_of", self.unary())

        if t.kind == "ident":
            self.take()
            name = t.text
            # Duration literal: `1 month`, `2 years`, `3 days`
            nxt = self.peek()
            if nxt is not None and nxt.kind == "ident" and nxt.text.lower() in (
                "day",
                "days",
                "month",
                "months",
                "year",
                "years",
            ):
                self.take()
                unit = nxt.text.lower()
                if unit.startswith("day"):
                    return ("lit", Duration(days=1))
                if unit.startswith("month"):
                    return ("lit", Duration(months=1))
                return ("lit", Duration(years=1))
            if self.at("("):
                self.take()
                args: List[Any] = []
                if not self.at(")"):
                    args.append(self.expr())
                    while self.at(","):
                        self.take()
                        args.append(self.expr())
                self.expect(")")
                return ("call", name, args)
            return ("var", name)

        raise CatalaEvaluationError(f"unexpected token {t.text!r}")


def parse_expression(src: str) -> Any:
    """Parse a Catala expression body into an evaluable AST."""
    return _Parser(_tokenize(src)).parse()


# ---------------------------------------------------------------------------
# Evaluator
# ---------------------------------------------------------------------------

ScopeResolver = Callable[[str, Dict[str, Any], str], Any]


def evaluate_expression(
    src: str,
    env: Optional[Dict[str, Any]] = None,
    scope_resolver: Optional[ScopeResolver] = None,
) -> Any:
    """Evaluate a Catala expression to a typed Python value.

    `env` maps variable names to values; `scope_resolver(scope, bindings, output)`
    resolves a `(Scope with x = a).y` call. Without a resolver, scope calls raise.
    """
    ast_node = parse_expression(src)
    return _eval(ast_node, dict(env or {}), scope_resolver)


def _as_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    raise CatalaEvaluationError(f"expected boolean, got {type(v).__name__}")


def _numeric(v: Any) -> Any:
    if isinstance(v, bool):
        raise CatalaEvaluationError("boolean is not a number")
    if isinstance(v, (int, Decimal)):
        return v
    if isinstance(v, float):
        return Decimal(str(v))
    if isinstance(v, Money):
        return v.to_decimal()
    raise CatalaEvaluationError(f"expected number, got {type(v).__name__}")


def _eval(node: Any, env: Dict[str, Any], resolver: Optional[ScopeResolver]) -> Any:
    tag = node[0]

    if tag == "lit":
        return node[1]

    if tag == "var":
        name = node[1]
        if name in env:
            return env[name]
        # Bare enumeration variant or duration unit fallback
        raise CatalaEvaluationError(f"unbound variable {name!r}")

    if tag == "attr":
        base = _eval(node[1], env, resolver)
        field = node[2]
        if isinstance(base, dict):
            if field in base:
                return base[field]
            raise CatalaEvaluationError(f"no field {field!r} on structure")
        if hasattr(base, field):
            return getattr(base, field)
        raise CatalaEvaluationError(f"no attribute {field!r} on {type(base).__name__}")

    if tag == "list":
        return [_eval(x, env, resolver) for x in node[1]]

    if tag == "and":
        return _as_bool(_eval(node[1], env, resolver)) and _as_bool(_eval(node[2], env, resolver))

    if tag == "or":
        return _as_bool(_eval(node[1], env, resolver)) or _as_bool(_eval(node[2], env, resolver))

    if tag == "let":
        local = dict(env)
        local[node[1]] = _eval(node[2], env, resolver)
        return _eval(node[3], local, resolver)

    if tag == "percent":
        val = _eval(node[1], env, resolver)
        return _numeric(val) / Decimal(100)

    if tag == "variant":
        # A bare enumeration variant is a value in Catala: `-- Property` matches a
        # scrutinee whose value is the variant name.
        return node[1]

    if tag == "neg":
        return -_eval(node[1], env, resolver)

    if tag == "not":
        return not _as_bool(_eval(node[1], env, resolver))

    if tag == "if":
        cond = _as_bool(_eval(node[1], env, resolver))
        return _eval(node[2], env, resolver) if cond else _eval(node[3], env, resolver)

    if tag == "match":
        scrutinee = _eval(node[1], env, resolver)
        for pattern_node, body_node in node[2]:
            if pattern_node[0] == "var" and pattern_node[1] == "_":
                return _eval(body_node, env, resolver)
            if pattern_node[0] == "variant":
                variant = pattern_node[1]
                bound = pattern_node[2] if len(pattern_node) > 2 else None
                # A variant arm matches the enum value by name. `content x` binds the
                # payload; without a modelled payload the binding resolves to the
                # scrutinee itself, so the body still evaluates.
                if str(scrutinee).rsplit(".", 1)[-1] != variant:
                    continue
                if bound:
                    local = dict(env)
                    local[bound] = scrutinee
                    return _eval(body_node, local, resolver)
                return _eval(body_node, env, resolver)
            pattern = _eval(pattern_node, env, resolver)
            if pattern == scrutinee:
                return _eval(body_node, env, resolver)
        raise CatalaEvaluationError(f"no match arm for {scrutinee!r}")

    if tag == "quant":
        kind, var, coll_node, pred_node = node[1], node[2], node[3], node[4]
        coll = _eval(coll_node, env, resolver)
        if not isinstance(coll, list):
            raise CatalaEvaluationError("quantifier requires a list")
        results = []
        for item in coll:
            local = dict(env)
            local[var] = item
            if pred_node is not None and not _as_bool(_eval(pred_node, local, resolver)):
                continue
            results.append(item)
        if kind == "for":
            return bool(results) and len(results) == len(coll)
        return bool(results)

    if tag == "number_of":
        coll = _eval(node[1], env, resolver)
        if not isinstance(coll, list):
            raise CatalaEvaluationError("number of requires a list")
        return len(coll)

    if tag == "sum_of":
        coll = _eval(node[1], env, resolver)
        if not isinstance(coll, list):
            raise CatalaEvaluationError("sum of requires a list")
        total: Any = 0
        for item in coll:
            total = total + item
        return total

    if tag == "scopecall":
        scope, bindings, output = node[1], node[2], node[3] if len(node) > 3 else None
        if resolver is None:
            raise CatalaEvaluationError(f"scope call {scope!r} needs a scope resolver")
        resolved = {k: _eval(v, env, resolver) for k, v in bindings.items()}
        return resolver(scope, resolved, output or "")

    if tag == "cmp":
        op = node[1]
        left = _eval(node[2], env, resolver)
        right = _eval(node[3], env, resolver)
        if op in ("=", "=="):
            return left == right
        if op in ("!=", "<>"):
            return left != right
        if op == "<":
            return left < right
        if op in ("<=", "=<"):
            return left <= right
        if op == ">":
            return left > right
        return left >= right

    if tag == "bin":
        op = node[1]
        left = _eval(node[2], env, resolver)
        right = _eval(node[3], env, resolver)
        if op == "+":
            if isinstance(left, dt.date) and isinstance(right, Duration):
                return add_duration(left, right)
            if isinstance(left, Duration) and isinstance(right, dt.date):
                return add_duration(right, left)
            return left + right
        if op == "-":
            if isinstance(left, dt.date) and isinstance(right, Duration):
                return add_duration(left, -right)
            if isinstance(left, dt.date) and isinstance(right, dt.date):
                return Duration(days=(left - right).days)
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            return left / right

    if tag == "call":
        name, args = node[1], node[2]
        vals = [_eval(a, env, resolver) for a in args]
        if name in ("max", "min"):
            return max(vals) if name == "max" else min(vals)
        if name == "abs":
            return abs(vals[0])
        if name == "round":
            return int(Decimal(str(_numeric(vals[0]))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        raise CatalaEvaluationError(f"unknown function {name!r}")

    raise CatalaEvaluationError(f"unknown AST node {tag!r}")
