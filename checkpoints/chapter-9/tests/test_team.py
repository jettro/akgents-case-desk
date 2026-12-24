import json
from pathlib import Path

import pytest
from akgentic.core import ActorSystem
from akgentic.core.messages import Message
from akgentic.core.messages.orchestrator import ErrorMessage

from meetup_talks import model
from meetup_talks.messages import (
    AnswerProposal,
    HandleProposal,
    PointsWritten,
    ProposalHandled,
    ProposalReviewed,
)
from meetup_talks.reviewer import Review
from meetup_talks.team import load_team_card, open_team
from meetup_talks.writer import Points

TEAM = Path("team.yaml").read_text()


def proposal(proposal_id: str, minutes: int) -> dict:
    return {
        "proposal_id": proposal_id,
        "title": f"Title of {proposal_id}",
        "description": "Something useful",
        "minutes": minutes,
    }


class FakeModel:
    """Gives fixed answers, and keeps the prompts that it got."""

    def __init__(self) -> None:
        self.review: Review | None = Review(decision="fits", reason="it is useful")
        self.points: list[str] | None = ["thank you", "see you there"]
        self.prompts: list[str] = []

    def ask(self, prompt, answer_type, config):
        self.prompts.append(prompt)
        if answer_type is Review and self.review:
            return self.review
        if answer_type is Points and self.points:
            return Points(points=self.points)
        raise RuntimeError("the model gives no answer")


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    fake = FakeModel()
    monkeypatch.setattr(model, "ask_model", fake.ask)
    return fake


@pytest.fixture
def folder(tmp_path):
    talks = [proposal("talk_1", 30), proposal("talk_45", 45), proposal("talk_46", 46)]
    (tmp_path / "proposals.json").write_text(json.dumps(talks))
    path = tmp_path / "proposals.json"
    (tmp_path / "team.yaml").write_text(
        TEAM.replace("proposals_file: proposals.json", f"proposals_file: {path}")
    )
    return tmp_path


def send(folder: Path, *messages: Message) -> ProposalHandled:
    """Send messages to the team, and return the answer to the last one."""
    system = ActorSystem()
    try:
        manager, team = open_team(system, folder / "data", folder / "team.yaml")
        for message in messages:
            system.tell(team.addrs["@Coordinator"], message)
            answer = system.listen(timeout=5)
        manager.stop_team(team.id)
        return answer
    finally:
        system.shutdown(timeout=5)


def test_the_team_handles_a_proposal(folder):
    answer = send(folder, HandleProposal(proposal_id="talk_1"))
    assert answer.decision == "fits"
    assert answer.points == ["thank you", "see you there"]


def test_an_unknown_proposal(folder):
    assert send(folder, HandleProposal(proposal_id="talk_9")).status == "unknown proposal"


def test_the_reviewer_sees_the_other_proposals_and_the_organiser_sees_the_title(folder, fake):
    fake.review = Review(decision="fits", reason="useful", same_subject_as="talk_45")
    answer = send(folder, HandleProposal(proposal_id="talk_1"))
    others = fake.prompts[0].split("The other proposals:")[1]
    assert "talk_45" in others and "talk_46" in others and '"talk_1"' not in others
    assert answer.decision == "fits"
    assert answer.same_subject_as == "Title of talk_45"


@pytest.mark.parametrize("wrong", ["talk_1", "talk_9"])
def test_the_same_subject_is_always_another_existing_proposal(folder, fake, wrong):
    fake.review = Review(decision="fits", reason="useful", same_subject_as=wrong)
    assert send(folder, HandleProposal(proposal_id="talk_1")).same_subject_as == ""


@pytest.mark.parametrize(
    ("proposal_id", "expected"), [("talk_45", "fits"), ("talk_46", "needs a change")]
)
def test_a_talk_of_more_than_45_minutes_never_fits(folder, proposal_id, expected):
    answer = send(folder, HandleProposal(proposal_id=proposal_id))
    assert answer.decision == expected
    assert ("45 minutes" in answer.reason) == (expected == "needs a change")


def test_a_long_talk_can_still_be_refused(folder, fake):
    fake.review = Review(decision="doesn't fit", reason="an advertisement")
    answer = send(folder, HandleProposal(proposal_id="talk_46"))
    assert (answer.decision, answer.reason) == ("doesn't fit", "an advertisement")


def test_without_a_review_the_proposal_waits_for_a_person(folder, fake):
    fake.review = None
    answer = send(folder, HandleProposal(proposal_id="talk_1"))
    assert answer.status == "waiting for a person"
    assert answer.decision is None
    assert len(fake.prompts) == 1  # the writer was not asked


def test_without_points_the_proposal_waits_for_a_person(folder, fake):
    fake.points = None
    answer = send(folder, HandleProposal(proposal_id="talk_1"))
    assert answer.status == "waiting for a person"
    assert answer.decision == "fits"


def test_a_waiting_proposal_can_be_tried_again(folder, fake):
    fake.points = None
    send(folder, HandleProposal(proposal_id="talk_1"))
    fake.points = ["thank you", "welcome"]
    answer = send(folder, HandleProposal(proposal_id="talk_1"))
    assert answer.status == "waiting for approval"
    assert len(fake.prompts) == 3  # one review, and two times the writer


def test_only_an_approval_makes_an_answer_final_also_after_a_restart(folder):
    first = send(folder, HandleProposal(proposal_id="talk_1"))
    assert (first.status, first.final) == ("waiting for approval", False)
    assert send(folder, AnswerProposal(proposal_id="talk_1")).final
    again = send(folder, HandleProposal(proposal_id="talk_1"))
    assert (again.status, again.final) == ("approved", True)


def test_changed_points_need_a_new_approval(folder, fake):
    send(folder, HandleProposal(proposal_id="talk_1"), AnswerProposal(proposal_id="talk_1"))
    fake.points = ["thank you", "bring a demo"]
    changed = send(folder, AnswerProposal(proposal_id="talk_1", comment="ask for a demo"))
    assert "ask for a demo" in fake.prompts[-1] and "see you there" in fake.prompts[-1]
    assert changed.points == ["thank you", "bring a demo"]
    assert not changed.final


def test_a_changed_decision_needs_a_new_approval(folder, fake):
    send(folder, HandleProposal(proposal_id="talk_1"), AnswerProposal(proposal_id="talk_1"))
    changed = send(folder, AnswerProposal(proposal_id="talk_1", decision="doesn't fit"))
    assert changed.decision == "doesn't fit"
    assert "The decision: doesn't fit" in fake.prompts[-1]
    assert not changed.final


def test_an_organiser_can_not_make_a_long_talk_fit(folder):
    send(folder, HandleProposal(proposal_id="talk_46"))
    answer = send(folder, AnswerProposal(proposal_id="talk_46", decision="fits"))
    assert answer.decision == "needs a change"
    assert "45 minutes" in answer.status


def test_without_points_there_is_nothing_to_approve(folder, fake):
    assert not send(folder, AnswerProposal(proposal_id="talk_1")).final
    fake.review = None
    send(folder, HandleProposal(proposal_id="talk_1"))
    answer = send(folder, AnswerProposal(proposal_id="talk_1"))
    assert (answer.status, answer.final) == ("there is nothing to approve", False)


def test_old_points_can_not_be_approved_when_the_new_ones_failed(folder, fake):
    send(folder, HandleProposal(proposal_id="talk_1"))
    fake.points = None
    answer = send(folder, AnswerProposal(proposal_id="talk_1", comment="ask for a demo"))
    assert (answer.status, answer.points) == ("waiting for a person", [])
    assert not send(folder, AnswerProposal(proposal_id="talk_1")).final
    fake.points = ["thank you", "bring a demo"]
    send(folder, HandleProposal(proposal_id="talk_1"))
    assert "ask for a demo" in fake.prompts[-1]  # the comment is not lost


def test_an_organiser_can_decide_without_the_model(folder, fake):
    fake.review = None
    send(folder, HandleProposal(proposal_id="talk_1"))
    comment = send(folder, AnswerProposal(proposal_id="talk_1", comment="be kind"))
    assert comment.status == "choose a decision first"
    answer = send(folder, AnswerProposal(proposal_id="talk_1", decision="fits"))
    assert (answer.decision, answer.status) == ("fits", "waiting for approval")


@pytest.mark.parametrize(
    "unexpected",
    [
        ProposalReviewed(proposal_id="talk_1", decision="doesn't fit", reason="no"),
        PointsWritten(proposal_id="talk_1", points=["you are the best", "come tomorrow"]),
    ],
)
def test_a_result_that_nobody_asked_for_changes_nothing(folder, unexpected):
    before = send(folder, HandleProposal(proposal_id="talk_1"), AnswerProposal(proposal_id="talk_1"))
    system = ActorSystem()
    try:
        manager, team = open_team(system, folder / "data", folder / "team.yaml")
        system.tell(team.addrs["@Coordinator"], unexpected)
        system.tell(team.addrs["@Coordinator"], HandleProposal(proposal_id="talk_1"))
        after = system.listen(timeout=5)
        errors = [m for m in team.orchestrator_proxy.get_messages() if isinstance(m, ErrorMessage)]
        manager.stop_team(team.id)
    finally:
        system.shutdown(timeout=5)
    assert after.final
    assert (after.decision, after.points) == (before.decision, before.points)
    assert errors == []


def test_points_do_not_count_while_the_team_waits_for_a_review(folder, monkeypatch):
    monkeypatch.setattr("meetup_talks.reviewer.ReviewerAgent.receiveMsg_ReviewProposal", ignore)
    system = ActorSystem()
    try:
        manager, team = open_team(system, folder / "data", folder / "team.yaml")
        coordinator = team.addrs["@Coordinator"]
        system.tell(coordinator, HandleProposal(proposal_id="talk_1"))
        system.tell(coordinator, PointsWritten(proposal_id="talk_1", points=["yes", "come"]))
        system.tell(coordinator, AnswerProposal(proposal_id="talk_1"))
        answer = system.listen(timeout=5)
        manager.stop_team(team.id)
    finally:
        system.shutdown(timeout=5)
    assert (answer.status, answer.points) == ("the team is still busy with this proposal", [])


def ignore(self, message, sender) -> None:
    """A reviewer that never answers."""


def test_a_proposal_that_changed_gets_a_new_review(folder):
    send(folder, HandleProposal(proposal_id="talk_1"), AnswerProposal(proposal_id="talk_1"))
    (folder / "proposals.json").write_text(json.dumps([proposal("talk_1", 60)]))
    answer = send(folder, AnswerProposal(proposal_id="talk_1", comment="thank them"))
    assert answer.status == "the proposal has changed, handle it again"
    answer = send(folder, HandleProposal(proposal_id="talk_1"))
    assert (answer.decision, answer.final) == ("needs a change", False)


def test_the_agents_have_no_tools_and_change_no_proposals(folder):
    for name in ("@Reviewer", "@Writer"):
        config = load_team_card(Path("team.yaml")).agent_cards[name].config
        assert not hasattr(config, "tools")
    before = (folder / "proposals.json").read_bytes()
    send(folder, HandleProposal(proposal_id="talk_1"), AnswerProposal(proposal_id="talk_1"))
    assert (folder / "proposals.json").read_bytes() == before
