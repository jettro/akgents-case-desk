# src/case_desk/main.py
import sys
from pathlib import Path

from akgentic.core import ActorSystem
from akgentic.core.messages.orchestrator import SentMessage

from case_desk.cases import load_cases
from case_desk.coordinator import CoordinatorAgent
from case_desk.messages import HandleCase
from case_desk.team import open_team


def main() -> None:
    case_ids = sys.argv[1:] or list(load_cases("cases.json"))
    system = ActorSystem()
    try:
        manager, team = open_team(system, Path("data"))
        print(f"Team {team.id}")

        for case_id in case_ids:
            system.tell(team.entry_addr, HandleCase(case_id=case_id))
        for _ in case_ids:
            answer = system.listen(timeout=60)
            print(f"{answer.case_id}: {answer.summary}")

        priorities = system.proxy_ask(team.entry_addr, CoordinatorAgent).get_priorities()
        print(f"\nPriorities: {priorities}")

        print("\nWho said what:")
        for event in team.orchestrator_proxy.get_messages():
            if isinstance(event, SentMessage):
                name = type(event.message).__name__
                print(f"  {event.sender.name} -> {event.recipient.name}: {name}")

        manager.stop_team(team.id)
    finally:
        system.shutdown(timeout=5)