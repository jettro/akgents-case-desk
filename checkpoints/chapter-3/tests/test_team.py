from pathlib import Path

import pytest
from akgentic.core import ActorSystem

from case_desk.messages import HandleCase
from case_desk.team import open_team


def handle(data: Path, case_id: str) -> str:
    system = ActorSystem()
    try:
        manager, team = open_team(system, data)
        system.tell(team.entry_addr, HandleCase(case_id=case_id))
        summary = system.listen(timeout=5).summary
        manager.stop_team(team.id)
        return summary
    finally:
        system.shutdown(timeout=5)


@pytest.mark.parametrize(
    ("case_id", "expected"),
    [("case_1", "priority 3"), ("case_2", "priority 1"), ("case_42", "unknown case")],
)
def test_the_team_handles_a_case(tmp_path, case_id, expected):
    assert expected in handle(tmp_path, case_id)


def test_the_team_remembers_a_decision_after_a_restart(tmp_path):
    handle(tmp_path, "case_2")
    assert "decided earlier" in handle(tmp_path, "case_2")
