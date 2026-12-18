from dataclasses import dataclass, field
from random import Random
from typing import Literal

Style = Literal["academic", "conversational", "casual", "technical"]


@dataclass
class Change:
    stage: str
    before: str
    after: str


@dataclass
class Context:
    rng: Random
    intensity: float          # 0.0 – 1.0
    style: Style
    changes: list[Change] = field(default_factory=list)

    def chance(self, p: float) -> bool:
        return self.rng.random() < p

    def record(self, stage: str, before: str, after: str) -> None:
        if before != after:
            self.changes.append(Change(stage, before.strip(), after.strip()))


def match_case(original: str, replacement: str) -> str:
    """Give `replacement` the leading capital of `original`."""
    if replacement and original[:1].isupper():
        return replacement[0].upper() + replacement[1:]
    return replacement
