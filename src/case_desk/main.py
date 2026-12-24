# src/case_desk/main.py
import argparse
from pathlib import Path

from akgentic.core import ActorSystem
from akgentic.core.messages import Message
from akgentic.core.messages.orchestrator import SentMessage

from case_desk.cases import load_cases
from case_desk.messages import AnswerPlan, CaseHandled, HandleCase
from case_desk.team import open_team


def read_command() -> list[Message]:
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*", help="the cases to handle, or none for all")
    parser.add_argument("--approve", metavar="CASE", help="approve the plan of a case")
    parser.add_argument("--change", nargs=2, metavar=("CASE", "COMMENT"), help="ask for changes")
    args = parser.parse_args()
    if args.approve:
        return [AnswerPlan(case_id=args.approve)]
    if args.change:
        return [AnswerPlan(case_id=args.change[0], comment=args.change[1])]
    return [HandleCase(case_id=case_id) for case_id in args.cases or load_cases("cases.json")]


def show(answer: CaseHandled) -> None:
    print(f"\n{answer.case_id}: {answer.summary}")
    for number, step in enumerate(answer.plan, start=1):
        print(f"  {number}. {step}")
    if answer.plan:
        print("  APPROVED" if answer.approved else "  Waiting for your approval")


def main() -> None:
    messages = read_command()
    system = ActorSystem()
    try:
        manager, team = open_team(system, Path("data/terminal"))
        for message in messages:
            system.tell(team.addrs["@Coordinator"], message)
        for _ in messages:
            show(system.listen(timeout=60))

        print("\nWho said what:")
        for event in team.orchestrator_proxy.get_messages():
            if isinstance(event, SentMessage):
                name = type(event.message).__name__
                print(f"  {event.sender.name} -> {event.recipient.name}: {name}")

        manager.stop_team(team.id)
    finally:
        system.shutdown(timeout=5)