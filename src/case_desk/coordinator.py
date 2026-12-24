# src/case_desk/coordinator.py
from akgentic.core import ActorAddress, Akgent, BaseState
from akgentic.core.utils import SerializableBaseModel

from case_desk.cases import CaseConfig, load_cases
from case_desk.messages import (
    AnswerPlan,
    AssessCase,
    CaseAssessed,
    CaseHandled,
    HandleCase,
    MakePlan,
    PlanMade,
)


class Decision(SerializableBaseModel):
    priority: int
    reason: str
    plan: list[str] = []
    approved: bool = False


class CoordinatorState(BaseState):
    decisions: dict[str, Decision] = {}


class CoordinatorAgent(Akgent[CaseConfig, CoordinatorState]):
    def on_start(self) -> None:
        self.state = CoordinatorState()
        self.state.observer(self)
        self.waiting: dict[str, ActorAddress] = {}

    def receiveMsg_HandleCase(self, message: HandleCase, sender: ActorAddress) -> None:
        case = load_cases(self.config.cases_file).get(message.case_id)
        if case is None:
            self.send(sender, CaseHandled(case_id=message.case_id, summary="unknown case"))
            return

        self.waiting[case.case_id] = sender
        decision = self.state.decisions.get(case.case_id)
        if decision is None:
            triage = self.orchestrator_proxy_ask.get_team_member("@Triage")
            self.send(triage, AssessCase(case_id=case.case_id, description=case.description))
        elif not decision.plan:
            self.ask_for_plan(case.case_id)
        else:
            self.report(case.case_id)

    def receiveMsg_CaseAssessed(self, message: CaseAssessed, sender: ActorAddress) -> None:
        if message.case_id not in self.waiting:
            return  # nobody asked for this
        self.state.decisions[message.case_id] = Decision(
            priority=message.priority, reason=message.reason
        )
        self.ask_for_plan(message.case_id)

    def receiveMsg_PlanMade(self, message: PlanMade, sender: ActorAddress) -> None:
        if message.case_id not in self.waiting:
            return  # nobody asked for this
        self.state.decisions[message.case_id].plan = message.steps
        self.report(message.case_id)

    def receiveMsg_AnswerPlan(self, message: AnswerPlan, sender: ActorAddress) -> None:
        decision = self.state.decisions.get(message.case_id)
        if decision is None or not decision.plan:
            self.send(sender, CaseHandled(case_id=message.case_id, summary="there is no plan"))
            return

        self.waiting[message.case_id] = sender
        decision.approved = not message.comment
        if decision.approved:
            self.report(message.case_id)
        else:
            self.ask_for_plan(message.case_id, message.comment)

    def ask_for_plan(self, case_id: str, comment: str = "") -> None:
        planner = self.orchestrator_proxy_ask.get_team_member("@Planner")
        request = MakePlan(
            case_id=case_id,
            description=load_cases(self.config.cases_file)[case_id].description,
            priority=self.state.decisions[case_id].priority,
            comment=comment,
        )
        self.send(planner, request)

    def report(self, case_id: str) -> None:
        decision = self.state.decisions[case_id]
        self.send(
            self.waiting.pop(case_id),
            CaseHandled(
                case_id=case_id,
                summary=f"priority {decision.priority}, because {decision.reason}",
                plan=decision.plan,
                approved=decision.approved,
            ),
        )

    def get_priorities(self) -> dict[str, int]:
        return {case_id: item.priority for case_id, item in self.state.decisions.items()}