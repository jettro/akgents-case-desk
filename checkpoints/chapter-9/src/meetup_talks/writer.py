import logging

from akgentic.core import ActorAddress, Akgent, BaseState
from pydantic import BaseModel, Field

from meetup_talks import model
from meetup_talks.messages import PointsWritten, WritePoints

logger = logging.getLogger(__name__)


class Points(BaseModel):
    points: list[str] = Field(min_length=2, max_length=4, description="The points, in order")


class WriterAgent(Akgent[model.ModelAgentConfig, BaseState]):
    def receiveMsg_WritePoints(self, message: WritePoints, sender: ActorAddress) -> None:
        prompt = self.config.prompt.format(
            proposal=message.proposal.model_dump_json(),
            decision=message.decision,
            reason=message.reason,
            points="; ".join(message.points) or "none",
            comment=message.comment or "none",
        )
        result = PointsWritten(proposal_id=message.proposal.proposal_id)
        try:
            result.points = model.ask_model(prompt, Points, self.config).points
        except Exception as error:
            logger.warning("The model wrote no points: %s", error)
        self.send(sender, result)
