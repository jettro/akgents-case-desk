from akgentic.core import ActorAddress, Akgent, BaseConfig, BaseState

from case_desk.messages import AssessCase, CaseAssessed

URGENT_WORDS = ("urgent", "outage", "immediately")


class TriageAgent(Akgent[BaseConfig, BaseState]):
    def receiveMsg_AssessCase(self, message: AssessCase, sender: ActorAddress) -> None:
        priority, reason = self.assess(message.description)
        self.send(
            sender,
            CaseAssessed(case_id=message.case_id, priority=priority, reason=reason),
        )

    def assess(self, description: str) -> tuple[int, str]:
        for word in URGENT_WORDS:
            if word in description.lower():
                return 1, f"the description contains '{word}'"
        return 3, "nothing in the description sounds urgent"
