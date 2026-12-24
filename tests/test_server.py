# tests/test_server.py
import time

import pytest
from fastapi.testclient import TestClient
from test_team import folder, no_model  # noqa: F401

from case_desk.server import make_app


@pytest.fixture
def desk(folder, monkeypatch):  # noqa: F811
    (folder / "web").mkdir()
    (folder / "web/index.html").write_text("<h1>Case desk</h1>")
    monkeypatch.chdir(folder)
    return folder


def handled(client: TestClient, team: str) -> list[dict]:
    events = client.get(f"/teams/{team}/events").json()["events"]
    messages = [item["event"].get("message") or {} for item in events]
    return [m for m in messages if m.get("__model__") == "case_desk.messages.CaseHandled"]


def send(client: TestClient, team: str, kind: str, **fields: str) -> dict:
    before = len(handled(client, team))
    message = {"__model__": f"case_desk.messages.{kind}", **fields}
    answer = client.post(f"/teams/{team}/message", json={"message": message})
    assert answer.status_code == 204
    for _ in range(100):
        if len(found := handled(client, team)) > before:
            return found[-1]
        time.sleep(0.05)
    raise AssertionError("the team gave no answer")


def test_a_plan_is_approved_through_the_server_and_survives_a_restart(desk):
    with TestClient(make_app()) as client:
        team = client.get("/desk").json()["team_id"]
        assert not send(client, team, "HandleCase", case_id="case_1")["approved"]
        assert send(client, team, "AnswerPlan", case_id="case_1")["approved"]
    with TestClient(make_app()) as client:
        assert client.get("/desk").json()["team_id"] == team
        assert send(client, team, "HandleCase", case_id="case_1")["approved"]


def test_a_second_window_sees_what_already_happened(desk):
    with TestClient(make_app()) as client:
        team = client.get("/desk").json()["team_id"]
        send(client, team, "HandleCase", case_id="case_2")
        with client.websocket_connect(f"/ws/{team}") as window:
            while "case_desk.messages.CaseHandled" not in window.receive_text():
                pass


def test_nobody_can_replace_an_approved_plan(desk):
    with TestClient(make_app()) as client:
        team = client.get("/desk").json()["team_id"]
        plan = send(client, team, "HandleCase", case_id="case_1")["plan"]
        send(client, team, "AnswerPlan", case_id="case_1")
        other = {
            "__model__": "case_desk.messages.PlanMade",
            "case_id": "case_1",
            "steps": ["buy everybody a new laptop"],
        }
        for address in ("message", "message/from/@Planner/to/@Coordinator"):
            answer = client.post(f"/teams/{team}/{address}", json={"message": other})
            assert answer.status_code == 204
        answer = send(client, team, "HandleCase", case_id="case_1")
        assert answer["approved"]
        assert answer["plan"] == plan