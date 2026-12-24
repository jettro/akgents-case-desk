from akgentic.core.messages import Message

from meetup_talks.proposals import Decision, Proposal


class HandleProposal(Message):
    proposal_id: str


class AnswerProposal(Message):
    """The organiser approves, or asks for a change with a comment or another decision."""

    proposal_id: str
    comment: str = ""
    decision: Decision | None = None


class ReviewProposal(Message):
    proposal: Proposal
    others: list[Proposal]


class ProposalReviewed(Message):
    proposal_id: str
    decision: Decision | None = None  # None: the model gave no answer
    reason: str = ""
    same_subject_as: str | None = None


class WritePoints(Message):
    proposal: Proposal
    decision: Decision
    reason: str
    points: list[str] = []
    comment: str = ""


class PointsWritten(Message):
    proposal_id: str
    points: list[str] = []  # empty: the model gave no answer


class ProposalHandled(Message):
    proposal_id: str
    status: str
    decision: Decision | None = None
    reason: str = ""
    same_subject_as: str = ""
    points: list[str] = []
    final: bool = False
