from pathlib import Path

from akgentic.agent import AgentConfig
from akgentic.core import ActorSystem, AgentCard, Akgent
from akgentic.llm import PromptTemplate
from akgentic.team import TeamCard, TeamCardMember, TeamManager, TeamRuntime, YamlEventStore
from akgentic.tool.team import TeamTool

from case_desk.case_tool import CaseTool
from case_desk.cases import CaseConfig
from case_desk.coordinator import CoordinatorAgent
from case_desk.model import CONFIG
from case_desk.model_triage import ModelTriageAgent
from case_desk.planner import PLANNER_PROMPT, PlannerAgent
from case_desk.triage import TriageAgent


def case_team(
    triage_class: type[TriageAgent], planner_class: type[Akgent], cases_file: str
) -> TeamCard:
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
    planner = AgentCard(
        description="Makes a plan for a case.",
        agent_class=planner_class,
        config=AgentConfig(
            name="@Planner",
            role="Planner",
            prompt=PromptTemplate(template=PLANNER_PROMPT),
            model_cfg=CONFIG.model_cfg,
            run_usage_limits=CONFIG.run_usage_limits,
            tools=[
                CaseTool(cases_file=cases_file, allow_notes=False),
                TeamTool(hire_team_members=False, fire_team_members=False),
            ],
        ),
    )
    return TeamCard(
        name="case-desk",
        description="Handles support cases.",
        entry_point=TeamCardMember(card=coordinator),
        members=[TeamCardMember(card=triage), TeamCardMember(card=planner)],
    )


def open_team(
    system: ActorSystem,
    data: Path,
    triage_class: type[TriageAgent] = ModelTriageAgent,
    planner_class: type[Akgent] = PlannerAgent,
    cases_file: str = "cases.json",
) -> tuple[TeamManager, TeamRuntime]:
    store = YamlEventStore(data)
    manager = TeamManager(actor_system=system, event_store=store)
    saved = store.list_teams()
    if saved:
        team_id = saved[0].team_id
        manager.stop_team(team_id)  # after a crash, the team is still marked as running
        return manager, manager.resume_team(team_id)
    return manager, manager.create_team(case_team(triage_class, planner_class, cases_file))
