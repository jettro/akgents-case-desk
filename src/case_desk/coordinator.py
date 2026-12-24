# src/case_desk/coordinator.py
from akgentic.core import ActorAddress, Akgent, BaseState
from akgentic.core.utils import SerializableBaseModel

from case_desk.cases import CaseConfig, load_cases
from case_desk.messages import AssessCase, CaseAssessed, CaseHandled, HandleCase


class Decision(SerializableBaseModel):
    priority: int
    reason: str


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

        decision = self.state.decisions.get(case.case_id)
        if decision is not None:
            summary = f"priority {decision.priority}, decided earlier"
            self.send(sender, CaseHandled(case_id=case.case_id, summary=summary))
            return

        self.waiting[case.case_id] = sender
        triage = self.orchestrator_proxy_ask.get_team_member("@Triage")
        self.send(triage, AssessCase(case_id=case.case_id, description=case.description))

    def receiveMsg_CaseAssessed(self, message: CaseAssessed, sender: ActorAddress) -> None:
        self.state.decisions[message.case_id] = Decision(
            priority=message.priority, reason=message.reason
        )
        self.send(
            self.waiting.pop(message.case_id),
            CaseHandled(
                case_id=message.case_id,
                summary=f"priority {message.priority}, because {message.reason}",
            ),
        )

    def get_priorities(self) -> dict[str, int]:
        return {case_id: item.priority for case_id, item in self.state.decisions.items()}