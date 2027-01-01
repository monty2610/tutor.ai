"""Builds the LangChain chain: prompt -> model -> validated LearningPlan.

Nothing here depends on one AI provider. TUTOR_MODEL picks the model as "provider:model".
"""

import os

from langchain.chat_models import init_chat_model
from langchain_core.runnables import Runnable

from tutor.prompts import PLAN_PROMPT
from tutor.schema import LearningPlan

DEFAULT_MODEL = "google_genai:gemini-4-hydrogen"


def build_chain() -> Runnable:
    model = init_chat_model(os.getenv("TUTOR_MODEL") or DEFAULT_MODEL, max_tokens=16000)
    return PLAN_PROMPT | model.with_structured_output(LearningPlan, method="json_schema")


def create_plan(topic: str) -> LearningPlan:
    topic = topic.strip()
    if not topic:
        raise ValueError("Topic must not be empty.")
    return build_chain().invoke({"topic": topic})
