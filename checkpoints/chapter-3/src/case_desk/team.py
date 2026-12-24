from pathlib import Path

from akgentic.core import ActorSystem, AgentCard, BaseConfig
from akgentic.team import TeamCard, TeamCardMember, TeamManager, TeamRuntime, YamlEventStore

from case_desk.coordinator import CoordinatorAgent
from case_desk.triage import TriageAgent

COORDINATOR = AgentCard(
    description="Receives the cases and keeps track of the decisions.",
    agent_class=CoordinatorAgent,
    config=BaseConfig(name="@Coordinator", role="Coordinator"),
)
TRIAGE = AgentCard(
    description="Decides how urgent a case is.",
    agent_class=TriageAgent,
    config=BaseConfig(name="@Triage", role="Triage"),
)
CASE_TEAM = TeamCard(
    name="case-desk",
    description="Handles support cases.",
    entry_point=TeamCardMember(card=COORDINATOR),
    members=[TeamCardMember(card=TRIAGE)],
)


def open_team(system: ActorSystem, data: Path) -> tuple[TeamManager, TeamRuntime]:
    store = YamlEventStore(data)
    manager = TeamManager(actor_system=system, event_store=store)
    saved = store.list_teams()
    if saved:
        team_id = saved[0].team_id
        manager.stop_team(team_id)  # after a crash, the team is still marked as running
        return manager, manager.resume_team(team_id)
    return manager, manager.create_team(CASE_TEAM)
