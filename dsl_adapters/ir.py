"""Shared Intermediate Representation (IR) for multi-DSL legal & AI-governance adapters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


class DslParseError(Exception):
    """Raised when a legal or policy DSL document violates expected syntax."""


@dataclass
class DslDeclaration:
    """Type, scope, entity, or predicate declaration inside a source DSL."""

    name: str
    kind: str  # scope | structure | enumeration | class | decl | category | attribute | meta
    fields: List[Dict[str, Any]] = field(default_factory=list)
    raw: str = ""


@dataclass
class DslRule:
    """Executable or normative rule extracted from a source DSL."""

    rule_id: str
    kind: str  # definition | rule | allow | deny | permit | forbid | legal_rule | article | fact | assert | defeasible_clause
    scope_or_pkg: str
    target: str
    condition: str = "true"
    body: str = ""
    label: str = ""
    exception_of: str = ""
    defeasible: bool = False
    source_ref: str = ""


@dataclass
class DslDocument:
    """Normalized AST container produced by every DSL adapter."""

    dsl: str
    title: str
    package_or_module: str
    includes: List[str] = field(default_factory=list)
    declarations: List[DslDeclaration] = field(default_factory=list)
    rules: List[DslRule] = field(default_factory=list)
    articles: List[Dict[str, Any]] = field(default_factory=list)
    tests: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def summary(self) -> Dict[str, Any]:
        """Return compact structural metrics for verification & bridging."""
        return {
            "dsl": self.dsl,
            "title": self.title,
            "package_or_module": self.package_or_module,
            "includes_count": len(self.includes),
            "declarations_count": len(self.declarations),
            "rules_count": len(self.rules),
            "articles_count": len(self.articles),
            "tests_count": len(self.tests),
        }
