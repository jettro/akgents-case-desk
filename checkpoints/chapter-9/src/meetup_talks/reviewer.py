import logging

from akgentic.core import ActorAddress, Akgent, BaseState
from pydantic import BaseModel, Field

from meetup_talks import model
from meetup_talks.messages import ProposalReviewed, ReviewProposal
from meetup_talks.proposals import Decision, Proposal

logger = logging.getLogger(__name__)


class Review(BaseModel):
    decision: Decision
    reason: str = Field(description="One short sentence that explains the decision")
    same_subject_as: str | None = Field(
        default=None, description="The id of another proposal about the same subject"
    )


def review(proposal: Proposal, others: list[Proposal], config: model.ModelAgentConfig) -> Review:
    prompt = config.prompt.format(
        proposal=proposal.model_dump_json(),
        others="\n".join(other.model_dump_json() for other in others) or "none",
    )
    return model.ask_model(prompt, Review, config)


class ReviewerAgent(Akgent[model.ModelAgentConfig, BaseState]):
    def receiveMsg_ReviewProposal(self, message: ReviewProposal, sender: ActorAddress) -> None:
        result = ProposalReviewed(proposal_id=message.proposal.proposal_id)
        try:
            answer = review(message.proposal, message.others, self.config)
            result.decision = answer.decision
            result.reason = answer.reason
            result.same_subject_as = answer.same_subject_as
        except Exception as error:
            logger.warning("The model gave no decision: %s", error)
        self.send(sender, result)
