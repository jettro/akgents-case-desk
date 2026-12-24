from typing import Literal

from akgentic.llm import LlmUsageEvent, ModelConfig, ReactAgent, ReactAgentConfig
from pydantic import BaseModel, Field

CONFIG = ReactAgentConfig(model_cfg=ModelConfig(provider="openai", model="gpt-6-luna"))

PROMPT = """You decide how urgent a support case is.

Priority 1: the whole company, or a large part of it, cannot work.
Priority 2: one person or one team cannot work.
Priority 3: everything else.

Judge what is really going on, not the words that the writer uses.

The case: {description}
"""


class Assessment(BaseModel):
    priority: Literal[1, 2, 3]
    reason: str = Field(description="One short sentence that explains the priority")


class UsagePrinter:
    def notify_event(self, event: object) -> None:
        if isinstance(event, LlmUsageEvent):
            tokens = f"{event.input_tokens} tokens in, {event.output_tokens} tokens out"
            print(f"[{event.model_name}: {tokens}, ${event.estimated_cost_usd:.5f}]")


def ask_model(description: str) -> Assessment:
    agent = ReactAgent(config=CONFIG, result_type=Assessment, observer=UsagePrinter())
    try:
        return agent.run_sync(PROMPT.format(description=description))
    finally:
        agent.close()
