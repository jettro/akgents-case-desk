# src/case_desk/messages.py
from akgentic.core.messages import Message


class AssessCase(Message):
    case_id: str
    description: str


class CaseAssessed(Message):
    case_id: str
    priority: int
    reason: str


class HandleCase(Message):
    case_id: str


class CaseHandled(Message):
    case_id: str
    summary: str
    plan: list[str] = []
    approved: bool = False


class MakePlan(Message):
    case_id: str
    description: str
    priority: int
    comment: str = ""

    def rendering(self) -> str:
        task = f"Make a plan for {self.case_id} (priority {self.priority}): {self.description}"
        if self.comment:
            task += f"\nYou made a plan for this case before. Change it: {self.comment}"
        return task


class PlanMade(Message):
    case_id: str
    steps: list[str]


class AnswerPlan(Message):
    case_id: str
    comment: str = ""