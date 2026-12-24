from akgentic.core import BaseConfig
from akgentic.llm import (
    LlmUsageEvent,
    ModelConfig,
    ReactAgent,
    ReactAgentConfig,
    RunUsageLimits,
)
from pydantic import BaseModel


class ModelAgentConfig(BaseConfig):
    prompt: str
    model_cfg: ModelConfig
    run_usage_limits: RunUsageLimits


class ModelPrinter:
    def notify_event(self, event: object) -> None:
        if isinstance(event, LlmUsageEvent):
            tokens = f"{event.input_tokens} tokens in, {event.output_tokens} tokens out"
            print(f"[{event.model_name}: {tokens}, ${event.estimated_cost_usd:.5f}]")


def ask_model[T: BaseModel](prompt: str, answer_type: type[T], config: ModelAgentConfig) -> T:
    """Ask one question. The model has no tools and remembers nothing afterwards."""
    agent = ReactAgent(
        config=ReactAgentConfig(
            model_cfg=config.model_cfg, run_usage_limits=config.run_usage_limits
        ),
        result_type=answer_type,
        observer=ModelPrinter(),
    )
    try:
        return agent.run_sync(prompt)
    finally:
        agent.close()
