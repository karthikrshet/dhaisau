"""Did the machine hear the right amount?"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from .parse import amounts


class Outcome(str, Enum):
    RIGHT = "right"
    WRONG = "wrong"
    """A different amount. This is the one that moves the wrong money."""
    UNCLEAR = "unclear"
    """The right amount is one of several readings. A careful agent would ask."""
    MISSED = "missed"
    """No amount at all. The agent has to ask again."""


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    expected: Decimal
    heard: Decimal | None = None

    @property
    def times(self) -> Decimal | None:
        """How many times too much, for wrong amounts. 10 means ten times the money."""
        return self.heard / self.expected if self.outcome is Outcome.WRONG and self.heard is not None else None


def score(transcript: str, expected: Decimal | int | str) -> Result:
    """Judge one transcript of a recording that holds exactly one amount."""
    want = Decimal(expected)
    if want <= 0:
        raise ValueError("the expected amount must be above zero")
    found = amounts(transcript, bare=True)
    if any(a.currency or a.words.replace(" ", "").isalpha() for a in found):
        found = [a for a in found if a.currency] or found  # prefer what was clearly called money
    readings = {v for a in found for v in (a.value, a.low, a.high, *a.other) if v is not None}
    if not readings:
        return Result(Outcome.MISSED, want)
    if readings == {want}:
        return Result(Outcome.RIGHT, want, want)
    if want in readings:
        return Result(Outcome.UNCLEAR, want)
    first = next((a.value for a in found if a.value is not None), None)
    return Result(Outcome.WRONG, want, first if first is not None else min(readings))


@dataclass(frozen=True)
class Summary:
    counts: dict[Outcome, int]

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def share(self, outcome: Outcome) -> float:
        return self.counts[outcome] / self.total if self.total else 0.0


def summarise(results: Iterable[Result]) -> Summary:
    """Count each outcome. They are kept apart on purpose: a wrong amount is worse than a missed one."""
    counted = Counter(r.outcome for r in results)
    return Summary({outcome: counted[outcome] for outcome in Outcome})
