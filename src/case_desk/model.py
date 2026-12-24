# src/case_desk/model.py
from typing import Literal

from akgentic.llm import (
    OUTPUT_TOOL_NAME,
    LlmUsageEvent,
    ModelConfig,
    ReactAgent,
    ReactAgentConfig,
    RunUsageLimits,
    ToolCallEvent,
)
from akgentic.tool import ToolCard, ToolFactory
from pydantic import BaseModel, Field
from pydantic_ai import ModelRetry

from case_desk.messages import AssessCase

CONFIG = ReactAgentConfig(
    model_cfg=ModelConfig(provider="openai", model="gpt-6-luna"),
    run_usage_limits=RunUsageLimits(run_request_limit=10, tool_calls_limit=5),
)

PROMPT = """You decide how urgent a support case is.

Priority 1: the whole company, or a large part of it, cannot work.
Priority 2: one person or one team cannot work.
Priority 3: everything else.

Judge what is really going on, not the words that the writer uses.

If the description mentions another case, read that case before you decide. If both
cases are about the same problem, give them the same priority and add a note to
{case_id} that names the other case.

The case: {case_id}
The description: {description}
"""


class Assessment(BaseModel):
    priority: Literal[1, 2, 3]
    reason: str = Field(description="One short sentence that explains the priority")


class ModelPrinter:
    def notify_event(self, event: object) -> None:
        if isinstance(event, ToolCallEvent) and event.tool_name != OUTPUT_TOOL_NAME:
            print(f"[tool {event.tool_name}: {event.arguments}]")
        if isinstance(event, LlmUsageEvent):
            tokens = f"{event.input_tokens} tokens in, {event.output_tokens} tokens out"
            print(f"[{event.model_name}: {tokens}, ${event.estimated_cost_usd:.5f}]")


def ask_model(case: AssessCase, tool_cards: list[ToolCard]) -> Assessment:
    tools = ToolFactory(tool_cards=tool_cards, retry_exception=ModelRetry).get_tools()
    agent = ReactAgent(config=CONFIG, result_type=Assessment, observer=ModelPrinter(), tools=tools)
    try:
        return agent.run_sync(PROMPT.format(case_id=case.case_id, description=case.description))
    finally:
        agent.close()