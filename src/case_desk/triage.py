# src/case_desk/triage.py
from akgentic.core import ActorAddress, Akgent, BaseState

from case_desk.cases import CaseConfig
from case_desk.messages import AssessCase, CaseAssessed

URGENT_WORDS = ("urgent", "outage", "immediately")


class TriageAgent(Akgent[CaseConfig, BaseState]):
    def receiveMsg_AssessCase(self, message: AssessCase, sender: ActorAddress) -> None:
        priority, reason = self.assess(message)
        self.send(
            sender,
            CaseAssessed(case_id=message.case_id, priority=priority, reason=reason),
        )

    def assess(self, case: AssessCase) -> tuple[int, str]:
        for word in URGENT_WORDS:
            if word in case.description.lower():
                return 1, f"the description contains '{word}'"
        return 3, "nothing in the description sounds urgent"