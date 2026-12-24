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