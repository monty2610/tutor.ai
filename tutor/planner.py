"""Builds the LangChain chain: prompt -> model -> validated LearningPlan.

Nothing here depends on one AI provider. TUTOR_MODEL picks the model as "provider:model".
"""

import logging
import os
import time

from langchain.chat_models import init_chat_model
from langchain_core.runnables import Runnable

from tutor.prompts import PLAN_PROMPT
from tutor.schema import LearningPlan

DEFAULT_MODEL = "google_genai:gemini-4-hydrogen"
DEFAULT_TIMEOUT = 120  # Seconds to wait for each attempt

logger = logging.getLogger(__name__)


def build_chain(model_name: str, timeout: float) -> Runnable:
    model = init_chat_model(model_name, max_tokens=16000, timeout=timeout, max_retries=3)
    return PLAN_PROMPT | model.with_structured_output(LearningPlan, method="json_schema")


def create_plan(topic: str, model_name: str | None = None) -> LearningPlan:
    topic = topic.strip()
    if not topic:
        raise ValueError("Topic must not be empty.")
    model_name = model_name or os.getenv("TUTOR_MODEL") or DEFAULT_MODEL
    timeout = float(os.getenv("TUTOR_TIMEOUT") or DEFAULT_TIMEOUT)

    chain = build_chain(model_name, timeout)
    logger.info("Asking %s for a plan. This can take a minute or more.", model_name)
    start = time.monotonic()
    plan = chain.invoke({"topic": topic})
    logger.info("Got the plan after %.1f seconds.", time.monotonic() - start)
    return plan
