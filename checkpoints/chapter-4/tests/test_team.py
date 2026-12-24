from pathlib import Path

import pytest
from akgentic.core import ActorSystem

from case_desk import model_triage
from case_desk.messages import HandleCase
from case_desk.model import Assessment
from case_desk.model_triage import ModelTriageAgent
from case_desk.team import open_team
from case_desk.triage import TriageAgent


def handle(data: Path, case_id: str, triage_class: type[TriageAgent] = TriageAgent) -> str:
    system = ActorSystem()
    try:
        manager, team = open_team(system, data, triage_class)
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


def test_the_answer_of_the_model_is_used(tmp_path, monkeypatch):
    answer = Assessment(priority=2, reason="one team cannot work")
    monkeypatch.setattr(model_triage, "ask_model", lambda description: answer)
    summary = handle(tmp_path, "case_1", ModelTriageAgent)
    assert summary == "priority 2, because one team cannot work"


def test_the_word_list_helps_when_the_model_fails(tmp_path, monkeypatch):
    def no_answer(description: str) -> Assessment:
        raise RuntimeError("no connection")

    monkeypatch.setattr(model_triage, "ask_model", no_answer)
    assert "priority 1" in handle(tmp_path, "case_2", ModelTriageAgent)
