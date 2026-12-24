from pathlib import Path
from typing import Literal

from akgentic.core.utils import SerializableBaseModel
from pydantic import TypeAdapter

Decision = Literal["fits", "needs a change", "doesn't fit"]

MAX_MINUTES = 45


class Proposal(SerializableBaseModel):
    proposal_id: str
    title: str
    description: str
    minutes: int


PROPOSAL_LIST = TypeAdapter(list[Proposal])


def load_proposals(proposals_file: str) -> dict[str, Proposal]:
    proposals = PROPOSAL_LIST.validate_json(Path(proposals_file).read_bytes())
    return {proposal.proposal_id: proposal for proposal in proposals}


def too_long(proposal: Proposal, decision: Decision | None) -> bool:
    return decision == "fits" and proposal.minutes > MAX_MINUTES


def check_length(proposal: Proposal, decision: Decision, reason: str) -> tuple[Decision, str]:
    if too_long(proposal, decision):
        return "needs a change", f"the talk must be at most {MAX_MINUTES} minutes. {reason}"
    return decision, reason
