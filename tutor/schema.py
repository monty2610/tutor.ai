"""The shape of the JSON response. The model sees the field descriptions."""

from pydantic import BaseModel, Field


class Module(BaseModel):
    title: str
    objective: str = Field(description="What the learner can do after this module")
    key_concepts: list[str]
    exercise: str = Field(description="One small hands-on task")
    estimated_hours: float


class LearningPlan(BaseModel):
    """A step-by-step plan for learning one technical topic."""

    topic: str
    summary: str = Field(description="What the topic is and why it matters, in 2-3 sentences")
    prerequisites: list[str] = Field(description="What to know before starting")
    modules: list[Module] = Field(description="Modules in the order to study them")
