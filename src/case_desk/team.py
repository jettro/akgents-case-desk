# src/case_desk/team.py
from pathlib import Path

from akgentic.core import ActorSystem, AgentCard
from akgentic.team import TeamCard, TeamCardMember, TeamManager, TeamRuntime, YamlEventStore

from case_desk.cases import CaseConfig
from case_desk.coordinator import CoordinatorAgent
from case_desk.model_triage import ModelTriageAgent
from case_desk.triage import TriageAgent


def case_team(triage_class: type[TriageAgent], cases_file: str) -> TeamCard:
    coordinator = AgentCard(
        description="Receives the cases and keeps track of the decisions.",
        agent_class=CoordinatorAgent,
        config=CaseConfig(name="@Coordinator", role="Coordinator", cases_file=cases_file),
    )
    triage = AgentCard(
        description="Decides how urgent a case is.",
        agent_class=triage_class,
        config=CaseConfig(name="@Triage", role="Triage", cases_file=cases_file),
    )
    return TeamCard(
        name="case-desk",
        description="Handles support cases.",
        entry_point=TeamCardMember(card=coordinator),
        members=[TeamCardMember(card=triage)],
    )


def open_team(
    system: ActorSystem,
    data: Path,
    triage_class: type[TriageAgent] = ModelTriageAgent,
    cases_file: str = "cases.json",
) -> tuple[TeamManager, TeamRuntime]:
    store = YamlEventStore(data)
    manager = TeamManager(actor_system=system, event_store=store)
    saved = store.list_teams()
    if saved:
        team_id = saved[0].team_id
        manager.stop_team(team_id)  # after a crash, the team is still marked as running
        return manager, manager.resume_team(team_id)
    return manager, manager.create_team(case_team(triage_class, cases_file))