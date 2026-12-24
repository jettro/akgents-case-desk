# tests/test_team.py
from pathlib import Path

import pytest
from akgentic.agent import AgentConfig
from akgentic.catalog import CatalogValidationError
from akgentic.core import ActorAddress, ActorSystem, Akgent, BaseState
from akgentic.core.messages import Message

from case_desk import model_triage
from case_desk.cases import Case, save_cases
from case_desk.messages import AnswerPlan, CaseHandled, HandleCase, MakePlan, PlanMade
from case_desk.model import Assessment
from case_desk.team import load_team_card, open_team

TEAM = Path("team.yaml").read_text()


class FixedPlanner(Akgent[AgentConfig, BaseState]):
    def receiveMsg_MakePlan(self, message: MakePlan, sender: ActorAddress) -> None:
        steps = ["look at it", message.comment or "solve it"]
        self.send(sender, PlanMade(case_id=message.case_id, steps=steps))


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    def no_answer(case, config) -> Assessment:
        raise RuntimeError("the tests do not call a model")

    monkeypatch.setattr(model_triage, "ask_model", no_answer)


@pytest.fixture
def folder(tmp_path):
    cases = [
        Case(case_id="case_1", description="The coffee machine is broken"),
        Case(case_id="case_2", description="Urgent: the mail server is down"),
    ]
    save_cases(str(tmp_path / "cases.json"), {case.case_id: case for case in cases})
    team = TEAM.replace("value: cases.json", f"value: {tmp_path / 'cases.json'}")
    team = team.replace("case_desk.planner.PlannerAgent", f"{__name__}.FixedPlanner")
    (tmp_path / "team.yaml").write_text(team)
    return tmp_path


def send(folder: Path, message: Message) -> CaseHandled:
    system = ActorSystem()
    try:
        manager, team = open_team(system, folder / "data", folder / "team.yaml")
        system.tell(team.addrs["@Coordinator"], message)
        answer = system.listen(timeout=5)
        manager.stop_team(team.id)
        return answer
    finally:
        system.shutdown(timeout=5)


@pytest.mark.parametrize(
    ("case_id", "expected"),
    [("case_1", "priority 3"), ("case_2", "priority 1"), ("case_42", "unknown case")],
)
def test_the_team_handles_a_case(folder, case_id, expected):
    assert expected in send(folder, HandleCase(case_id=case_id)).summary


def test_a_plan_waits_until_a_person_approves_it(folder):
    first = send(folder, HandleCase(case_id="case_1"))
    assert first.plan == ["look at it", "solve it"]
    assert not first.approved
    assert send(folder, AnswerPlan(case_id="case_1")).approved
    assert send(folder, HandleCase(case_id="case_1")).approved


def test_a_changed_plan_needs_a_new_approval(folder):
    send(folder, HandleCase(case_id="case_1"))
    send(folder, AnswerPlan(case_id="case_1"))
    changed = send(folder, AnswerPlan(case_id="case_1", comment="call the supplier"))
    assert changed.plan == ["look at it", "call the supplier"]
    assert not changed.approved


def test_without_a_plan_there_is_nothing_to_approve(folder):
    answer = send(folder, AnswerPlan(case_id="case_1"))
    assert answer.summary == "there is no plan"
    assert not answer.approved


def test_the_answer_of_the_model_is_used(folder, monkeypatch):
    answer = Assessment(priority=2, reason="one team cannot work")
    monkeypatch.setattr(model_triage, "ask_model", lambda case, config: answer)
    summary = send(folder, HandleCase(case_id="case_1")).summary
    assert summary == "priority 2, because one team cannot work"


def test_the_planner_can_not_write_notes_or_change_the_team():
    planner = load_team_card(Path("team.yaml")).agent_cards["@Planner"]
    case_tool, team_tool = planner.config.tools
    assert not case_tool.allow_notes
    assert not team_tool.hire_team_members
    assert not team_tool.fire_team_members


def test_a_mistake_in_the_team_file_is_found(tmp_path):
    (tmp_path / "team.yaml").write_text(TEAM.replace("tool_calls_limit", "tool_call_limit"))
    with pytest.raises(CatalogValidationError, match="unknown key 'tool_call_limit'"):
        load_team_card(tmp_path / "team.yaml")


def test_an_older_team_is_reported(folder, capsys):
    send(folder, HandleCase(case_id="case_1"))
    assert "older than" not in capsys.readouterr().out
    team_file = folder / "team.yaml"
    team_file.write_text(team_file.read_text().replace("two to four", "at most two"))
    send(folder, HandleCase(case_id="case_1"))
    assert "older than" in capsys.readouterr().out