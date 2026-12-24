import argparse
from pathlib import Path

from akgentic.core import ActorSystem
from akgentic.core.messages import Message
from akgentic.core.messages.orchestrator import SentMessage
from pydantic import ValidationError

from meetup_talks.messages import AnswerProposal, HandleProposal, ProposalHandled
from meetup_talks.proposals import load_proposals
from meetup_talks.team import open_team


def read_command(words: list[str] | None = None) -> list[Message]:
    parser = argparse.ArgumentParser()
    parser.add_argument("proposals", nargs="*", help="the proposals to handle, or none for all")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--approve", metavar="ID", help="make an answer final")
    group.add_argument("--change", nargs=2, metavar=("ID", "COMMENT"), help="ask for new points")
    group.add_argument(
        "--decide",
        nargs=2,
        metavar=("ID", "DECISION"),
        help="choose: fits, needs a change, or doesn't fit",
    )
    args = parser.parse_args(words)
    if args.approve:
        return [AnswerProposal(proposal_id=args.approve)]
    if args.change:
        proposal_id, comment = args.change
        if not comment.strip():
            parser.error("the comment is empty")
        return [AnswerProposal(proposal_id=proposal_id, comment=comment)]
    if args.decide:
        proposal_id, decision = args.decide
        try:
            return [AnswerProposal(proposal_id=proposal_id, decision=decision)]
        except ValidationError:
            parser.error("choose: fits, needs a change, or doesn't fit")
    ids = args.proposals or load_proposals("proposals.json")
    return [HandleProposal(proposal_id=proposal_id) for proposal_id in ids]


def show(answer: ProposalHandled) -> None:
    print(f"\n{answer.proposal_id}: {answer.decision or 'no decision'}")
    if answer.reason:
        print(f"  Reason: {answer.reason}")
    if answer.same_subject_as:
        print(f"  Same subject as: {answer.same_subject_as}")
    for number, point in enumerate(answer.points, start=1):
        print(f"  {number}. {point}")
    print(f"  Status: {answer.status}")


def main() -> None:
    messages = read_command()
    system = ActorSystem()
    try:
        manager, team = open_team(system, Path("data/terminal"))
        for message in messages:
            system.tell(team.addrs["@Coordinator"], message)
        for _ in messages:
            show(system.listen(timeout=60))

        print("\nWho said what, since this team started:")
        for event in team.orchestrator_proxy.get_messages():
            if isinstance(event, SentMessage):
                name = type(event.message).__name__
                print(f"  {event.sender.name} -> {event.recipient.name}: {name}")

        manager.stop_team(team.id)
    finally:
        system.shutdown(timeout=5)
