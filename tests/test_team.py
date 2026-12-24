# tests/test_team.py
from pathlib import Path

import pytest
from akgentic.core import ActorSystem

from case_desk import model_triage
from case_desk.cases import Case, save_cases
from case_desk.messages import HandleCase
from case_desk.model import Assessment
from case_desk.model_triage import ModelTriageAgent
from case_desk.team import open_team
from case_desk.triage import TriageAgent


@pytest.fixture
def folder(tmp_path):
    cases = [
        Case(case_id="case_1", description="The coffee machine is broken"),
        Case(case_id="case_2", description="Urgent: the mail server is down"),
    ]
    save_cases(str(tmp_path / "cases.json"), {case.case_id: case for case in cases})
    return tmp_path


def handle(folder: Path, case_id: str, triage_class: type[TriageAgent] = TriageAgent) -> str:
    system = ActorSystem()
    try:
        cases_file = str(folder / "cases.json")
        manager, team = open_team(system, folder / "data", triage_class, cases_file)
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
def test_the_team_handles_a_case(folder, case_id, expected):
    assert expected in handle(folder, case_id)


def test_the_team_remembers_a_decision_after_a_restart(folder):
    handle(folder, "case_2")
    assert "decided earlier" in handle(folder, "case_2")


def test_the_answer_of_the_model_is_used(folder, monkeypatch):
    answer = Assessment(priority=2, reason="one team cannot work")
    monkeypatch.setattr(model_triage, "ask_model", lambda case, tool_cards: answer)
    summary = handle(folder, "case_1", ModelTriageAgent)
    assert summary == "priority 2, because one team cannot work"


def test_the_word_list_helps_when_the_model_fails(folder, monkeypatch):
    def no_answer(case, tool_cards) -> Assessment:
        raise RuntimeError("no connection")

    monkeypatch.setattr(model_triage, "ask_model", no_answer)
    assert "priority 1" in handle(folder, "case_2", ModelTriageAgent)