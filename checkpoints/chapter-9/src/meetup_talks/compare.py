from pathlib import Path

from pydantic import BaseModel, TypeAdapter

from meetup_talks.proposals import Decision, check_length, load_proposals
from meetup_talks.reviewer import review
from meetup_talks.team import load_team_card


class OurDecision(BaseModel):
    proposal_id: str
    decision: Decision
    same_subject_as: str | None = None


def main() -> None:
    """Compare the decisions of the model, after the length rule, with our own."""
    ours = TypeAdapter(list[OurDecision]).validate_json(Path("our_decisions.json").read_bytes())
    proposals = load_proposals("proposals.json")
    config = load_team_card(Path("team.yaml")).agent_cards["@Reviewer"].config
    same = 0
    for our in ours:
        proposal = proposals[our.proposal_id]
        others = [other for other in proposals.values() if other != proposal]
        answer = review(proposal, others, config)
        decision, reason = check_length(proposal, answer.decision, answer.reason)
        same += decision == our.decision
        print(f"\n{proposal.title}: {'same' if decision == our.decision else 'DIFFERENT'}")
        print(f"  Ours: {our.decision}. Model: {answer.decision}. After the rule: {decision}.")
        print(f"  Reason: {reason}")
        print(f"  Same subject: ours {our.same_subject_as}, model {answer.same_subject_as}")
    print(f"\n{same} of {len(ours)} decisions are the same")
