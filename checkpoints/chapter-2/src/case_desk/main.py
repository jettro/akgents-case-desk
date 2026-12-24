import sys

from akgentic.core import ActorSystem
from akgentic.core.messages.orchestrator import SentMessage

from case_desk.cases import CASES
from case_desk.coordinator import CoordinatorAgent
from case_desk.messages import HandleCase
from case_desk.team import start_team


def main() -> None:
    case_ids = sys.argv[1:] or list(CASES)
    system = ActorSystem()
    try:
        orchestrator, coordinator = start_team(system)

        for case_id in case_ids:
            system.tell(coordinator, HandleCase(case_id=case_id))
        for _ in case_ids:
            answer = system.listen(timeout=5)
            print(f"{answer.case_id}: {answer.summary}")

        priorities = system.proxy_ask(coordinator, CoordinatorAgent).get_priorities()
        print(f"\nPriorities: {priorities}")

        print("\nWho said what:")
        for event in orchestrator.get_messages():
            if isinstance(event, SentMessage):
                name = type(event.message).__name__
                print(f"  {event.sender.name} -> {event.recipient.name}: {name}")
    finally:
        system.shutdown(timeout=5)
