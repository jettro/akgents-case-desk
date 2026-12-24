from pathlib import Path

import pytest
from akgentic.agent import AgentConfig
from akgentic.core import ActorAddress, ActorSystem, Akgent, BaseState
from akgentic.core.messages import Message

from case_desk import model_triage
from case_desk.cases import Case, save_cases
from case_desk.messages import AnswerPlan, CaseHandled, HandleCase, MakePlan, PlanMade
from case_desk.model import Assessment
from case_desk.model_triage import ModelTriageAgent
from case_desk.team import open_team
from case_desk.triage import TriageAgent


class FixedPlanner(Akgent[AgentConfig, BaseState]):
    def receiveMsg_MakePlan(self, message: MakePlan, sender: ActorAddress) -> None:
        steps = ["look at it", message.comment or "solve it"]
        self.send(sender, PlanMade(case_id=message.case_id, steps=steps))


@pytest.fixture
def folder(tmp_path):
    cases = [
        Case(case_id="case_1", description="The coffee machine is broken"),
        Case(case_id="case_2", description="Urgent: the mail server is down"),
    ]
    save_cases(str(tmp_path / "cases.json"), {case.case_id: case for case in cases})
    return tmp_path


def send(
    folder: Path, message: Message, triage_class: type[TriageAgent] = TriageAgent
) -> CaseHandled:
    system = ActorSystem()
    try:
        cases_file = str(folder / "cases.json")
        manager, team = open_team(system, folder / "data", triage_class, FixedPlanner, cases_file)
        system.tell(team.entry_addr, message)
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
    monkeypatch.setattr(model_triage, "ask_model", lambda case, tool_cards: answer)
    summary = send(folder, HandleCase(case_id="case_1"), ModelTriageAgent).summary
    assert summary == "priority 2, because one team cannot work"


def test_the_word_list_helps_when_the_model_fails(folder, monkeypatch):
    def no_answer(case, tool_cards) -> Assessment:
        raise RuntimeError("no connection")

    monkeypatch.setattr(model_triage, "ask_model", no_answer)
    assert "priority 1" in send(folder, HandleCase(case_id="case_2"), ModelTriageAgent).summary
