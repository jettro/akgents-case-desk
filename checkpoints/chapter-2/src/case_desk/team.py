from akgentic.core import ActorAddress, ActorSystem, BaseConfig, Orchestrator

from case_desk.coordinator import CoordinatorAgent
from case_desk.triage import TriageAgent


def start_team(system: ActorSystem) -> tuple[Orchestrator, ActorAddress]:
    address = system.createActor(
        Orchestrator, config=BaseConfig(name="@Orchestrator", role="Orchestrator")
    )
    orchestrator = system.proxy_ask(address, Orchestrator)
    orchestrator.createActor(TriageAgent, config=BaseConfig(name="@Triage", role="Triage"))
    coordinator = orchestrator.createActor(
        CoordinatorAgent, config=BaseConfig(name="@Coordinator", role="Coordinator")
    )
    return orchestrator, coordinator
