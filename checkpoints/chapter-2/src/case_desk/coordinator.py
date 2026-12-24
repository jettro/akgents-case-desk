from akgentic.core import ActorAddress, Akgent, BaseConfig, BaseState

from case_desk.cases import CASES
from case_desk.messages import AssessCase, CaseAssessed, CaseHandled, HandleCase


class CoordinatorState(BaseState):
    priorities: dict[str, int] = {}


class CoordinatorAgent(Akgent[BaseConfig, CoordinatorState]):
    def on_start(self) -> None:
        self.state = CoordinatorState()
        self.state.observer(self)
        self.waiting: dict[str, ActorAddress] = {}

    def receiveMsg_HandleCase(self, message: HandleCase, sender: ActorAddress) -> None:
        case = CASES.get(message.case_id)
        if case is None:
            self.send(sender, CaseHandled(case_id=message.case_id, summary="unknown case"))
            return

        self.waiting[case.case_id] = sender
        triage = self.orchestrator_proxy_ask.get_team_member("@Triage")
        self.send(triage, AssessCase(case_id=case.case_id, description=case.description))

    def receiveMsg_CaseAssessed(self, message: CaseAssessed, sender: ActorAddress) -> None:
        self.state.priorities[message.case_id] = message.priority
        self.send(
            self.waiting.pop(message.case_id),
            CaseHandled(
                case_id=message.case_id,
                summary=f"priority {message.priority}, because {message.reason}",
            ),
        )

    def get_priorities(self) -> dict[str, int]:
        return dict(self.state.priorities)
