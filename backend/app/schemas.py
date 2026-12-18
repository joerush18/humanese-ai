from typing import Literal

from pydantic import BaseModel, Field


class Stages(BaseModel):
    phrases: bool = True
    transitions: bool = True
    contractions: bool = True
    synonyms: bool = True
    rhythm: bool = True


class HumanizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=50_000)
    intensity: int = Field(60, ge=0, le=100)
    style: Literal["academic", "conversational", "casual", "technical"] = "academic"
    seed: int | None = Field(None, ge=0, description="Reuse a returned seed to reproduce an output.")
    protected_terms: list[str] = Field(default_factory=list, max_length=200)
    stages: Stages = Field(default_factory=Stages)


class ChangeOut(BaseModel):
    stage: str
    before: str
    after: str


class HumanizeResponse(BaseModel):
    text: str
    seed: int
    changes: list[ChangeOut]
    words_in: int
    words_out: int
    elapsed_ms: float
