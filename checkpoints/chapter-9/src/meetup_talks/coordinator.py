from akgentic.core import ActorAddress, Akgent, BaseConfig, BaseState
from akgentic.core.messages import Message
from akgentic.core.utils import SerializableBaseModel

from meetup_talks.messages import (
    AnswerProposal,
    HandleProposal,
    PointsWritten,
    ProposalHandled,
    ProposalReviewed,
    ReviewProposal,
    WritePoints,
)
from meetup_talks.proposals import (
    MAX_MINUTES,
    Decision,
    Proposal,
    check_length,
    load_proposals,
    too_long,
)

BUSY = "the team is still busy with this proposal"


class CoordinatorConfig(BaseConfig):
    proposals_file: str = "proposals.json"


class Answer(SerializableBaseModel):
    proposal: Proposal
    decision: Decision | None = None
    reason: str = ""
    same_subject_as: str = ""
    points: list[str] = []
    comment: str = ""
    ready: bool = False  # the points belong to the decision and the last comment
    approved: bool = False

    def status(self) -> str:
        if self.approved:
            return "approved"
        return "waiting for approval" if self.ready else "waiting for a person"


class CoordinatorState(BaseState):
    answers: dict[str, Answer] = {}


class CoordinatorAgent(Akgent[CoordinatorConfig, CoordinatorState]):
    def on_start(self) -> None:
        self.state = CoordinatorState()
        self.state.observer(self)
        # Who waits for a proposal, and which message has to come first
        self.waiting: dict[str, tuple[ActorAddress, type[Message]]] = {}

    # Messages from the organiser

    def receiveMsg_HandleProposal(self, message: HandleProposal, sender: ActorAddress) -> None:
        proposals = load_proposals(self.config.proposals_file)
        proposal = proposals.pop(message.proposal_id, None)
        if proposal is None:
            self.report(sender, message.proposal_id, "unknown proposal")
            return
        if proposal.proposal_id in self.waiting:
            self.report(sender, proposal.proposal_id, BUSY)
            return

        answer = self.state.answers.get(proposal.proposal_id)
        if answer is None or answer.decision is None or answer.proposal != proposal:
            self.state.answers[proposal.proposal_id] = Answer(proposal=proposal)
            self.waiting[proposal.proposal_id] = (sender, ProposalReviewed)
            request = ReviewProposal(proposal=proposal, others=list(proposals.values()))
            self.send(self.member("@Reviewer"), request)
        elif not answer.ready:
            self.ask_for_points(answer, sender)
        else:
            self.report(sender, proposal.proposal_id)

    def receiveMsg_AnswerProposal(self, message: AnswerProposal, sender: ActorAddress) -> None:
        answer = self.state.answers.get(message.proposal_id)
        if problem := self.find_problem(message, answer):
            self.report(sender, message.proposal_id, problem)
            return

        if not message.decision and not message.comment:
            answer.approved = True
            self.report(sender, message.proposal_id)
            return

        answer.approved = False
        answer.ready = False
        answer.comment = message.comment
        if message.decision:
            answer.decision = message.decision
            answer.reason = "the organiser decided this"
            answer.points = []
        self.ask_for_points(answer, sender)

    def find_problem(self, message: AnswerProposal, answer: Answer | None) -> str:
        if answer is None:
            return "this proposal is not handled yet"
        if message.proposal_id in self.waiting:
            return BUSY
        if load_proposals(self.config.proposals_file).get(message.proposal_id) != answer.proposal:
            return "the proposal has changed, handle it again"
        if too_long(answer.proposal, message.decision):
            return f"a talk of more than {MAX_MINUTES} minutes never fits without a change"
        if message.comment and not (message.decision or answer.decision):
            return "choose a decision first"
        if not (message.decision or message.comment or answer.ready):
            return "there is nothing to approve"
        return ""

    # Messages from the other agents

    def receiveMsg_ProposalReviewed(self, message: ProposalReviewed, sender: ActorAddress) -> None:
        organiser = self.who_asked_for(message)
        if organiser is None:
            return
        if message.decision is None:
            self.report(organiser, message.proposal_id)
            return
        answer = self.state.answers[message.proposal_id]
        answer.decision, answer.reason = check_length(
            answer.proposal, message.decision, message.reason
        )
        other = load_proposals(self.config.proposals_file).get(message.same_subject_as or "")
        if other and other.proposal_id != message.proposal_id:
            answer.same_subject_as = other.title
        self.ask_for_points(answer, organiser)

    def receiveMsg_PointsWritten(self, message: PointsWritten, sender: ActorAddress) -> None:
        organiser = self.who_asked_for(message)
        if organiser is None:
            return
        if message.points:
            answer = self.state.answers[message.proposal_id]
            answer.points = message.points
            answer.ready = True
        self.report(organiser, message.proposal_id)

    # Helpers

    def who_asked_for(self, message: ProposalReviewed | PointsWritten) -> ActorAddress | None:
        organiser, expected = self.waiting.get(message.proposal_id, (None, None))
        if expected is not type(message):
            return None  # nobody asked for this
        del self.waiting[message.proposal_id]
        return organiser

    def ask_for_points(self, answer: Answer, organiser: ActorAddress) -> None:
        self.waiting[answer.proposal.proposal_id] = (organiser, PointsWritten)
        request = WritePoints(
            proposal=answer.proposal,
            decision=answer.decision,
            reason=answer.reason,
            points=answer.points,
            comment=answer.comment,
        )
        self.send(self.member("@Writer"), request)

    def report(self, organiser: ActorAddress, proposal_id: str, problem: str = "") -> None:
        result = ProposalHandled(proposal_id=proposal_id, status=problem)
        if answer := self.state.answers.get(proposal_id):
            result.status = problem or answer.status()
            result.decision = answer.decision
            result.reason = answer.reason
            result.same_subject_as = answer.same_subject_as
            result.points = answer.points if answer.ready else []
            result.final = answer.approved
        self.send(organiser, result)

    def member(self, name: str) -> ActorAddress:
        return self.orchestrator_proxy_ask.get_team_member(name)
