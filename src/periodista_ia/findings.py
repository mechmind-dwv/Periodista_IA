"""Findings: statements with a certainty label, verifiable citations and review.

Encodes the rules of docs/METHODOLOGY.md so they can be tested:
- no citation, no finding;
- G3-G6 must never use language of guilt;
- nothing is publishable without a named human reviewer and verified citations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from .vault import Vault


class Certainty(StrEnum):
    G1 = "G1"  # final court judgment
    G2 = "G2"  # non-final ruling / appealed conviction
    G3 = "G3"  # judicial investigation / indictment
    G4 = "G4"  # official report / audit
    G5 = "G5"  # press report
    G6 = "G6"  # statistical anomaly


_NO_GUILT_LANGUAGE = {Certainty.G3, Certainty.G4, Certainty.G5, Certainty.G6}

_GUILT_RE = re.compile(
    r"\b(culpables?|corruptos?|corruptas?|delincuentes?|criminales?|"
    r"ladr[oó]n(?:es)?|estafador(?:es)?|prevaricador(?:es)?|"
    r"guilty|criminals?|thieves|crooks?)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Citation:
    sha256: str
    quote: str
    locator: str | None = None  # e.g. "p. 12, par. 3"


@dataclass(frozen=True)
class Finding:
    statement: str
    certainty: Certainty
    citations: tuple[Citation, ...]
    reviewer: str | None = None

    def __post_init__(self) -> None:
        if not self.statement or not self.statement.strip():
            raise ValueError("statement is required")
        if not self.citations:
            raise ValueError("a finding needs at least one citation")
        if any(not c.quote or not c.quote.strip() for c in self.citations):
            raise ValueError("every citation needs a quote")
        if self.certainty in _NO_GUILT_LANGUAGE and _GUILT_RE.search(self.statement):
            raise ValueError(
                f"{self.certainty.value} findings must not use language of guilt"
            )

    def citations_verified(self, vault: Vault) -> bool:
        return all(vault.contains_quote(c.sha256, c.quote) for c in self.citations)

    def is_publishable(self, vault: Vault) -> bool:
        has_reviewer = bool(self.reviewer and self.reviewer.strip())
        return has_reviewer and self.citations_verified(vault)
