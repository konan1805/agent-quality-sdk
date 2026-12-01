from uuid import uuid4

from pydantic import BaseModel, Field


class AgentInput(BaseModel):
    run_id: str = Field(default_factory=lambda: str(uuid4()))
    agent_id: str
    question: str


class AgentOutput(BaseModel):
    run_id: str
    agent_id: str
    answer: str
    sources: list[str] = Field(default_factory=list)
    success: bool
    trace_id: str | None = None


class EvaluationScore(BaseModel):
    run_id: str
    metric: str
    score: float = Field(ge=0, le=1)
    reason: str
