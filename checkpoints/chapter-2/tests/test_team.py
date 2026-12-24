import pytest
from akgentic.core import ActorSystem

from case_desk.messages import HandleCase
from case_desk.team import start_team


@pytest.fixture
def system():
    system = ActorSystem()
    yield system
    system.shutdown(timeout=5)


@pytest.mark.parametrize(
    ("case_id", "expected"),
    [("case_1", "priority 3"), ("case_2", "priority 1"), ("case_42", "unknown case")],
)
def test_the_team_handles_a_case(system, case_id, expected):
    _, coordinator = start_team(system)
    system.tell(coordinator, HandleCase(case_id=case_id))
    assert expected in system.listen(timeout=5).summary
