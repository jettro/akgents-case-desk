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

from case_desk.cases import CaseConfig
from case_desk.messages import AssessCase


class TriageConfig(CaseConfig):
    prompt: str
    model_cfg: ModelConfig
    run_usage_limits: RunUsageLimits
    tools: list[ToolCard] = []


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


def ask_model(case: AssessCase, config: TriageConfig) -> Assessment:
    tools = ToolFactory(tool_cards=config.tools, retry_exception=ModelRetry).get_tools()
    agent = ReactAgent(
        config=ReactAgentConfig(
            model_cfg=config.model_cfg, run_usage_limits=config.run_usage_limits
        ),
        result_type=Assessment,
        observer=ModelPrinter(),
        tools=tools,
    )
    try:
        prompt = config.prompt.format(case_id=case.case_id, description=case.description)
        return agent.run_sync(prompt)
    finally:
        agent.close()