import pytest
from test_team import fake, folder  # noqa: F401

from meetup_talks import compare, main
from meetup_talks.messages import AnswerProposal, HandleProposal
from meetup_talks.reviewer import Review


@pytest.mark.parametrize(
    ("words", "kind", "fields"),
    [
        (["talk_1"], HandleProposal, {"proposal_id": "talk_1"}),
        (["--approve", "talk_1"], AnswerProposal, {"comment": "", "decision": None}),
        (["--change", "talk_1", "be kind"], AnswerProposal, {"comment": "be kind"}),
        (["--decide", "talk_1", "doesn't fit"], AnswerProposal, {"decision": "doesn't fit"}),
    ],
)
def test_a_command_becomes_a_message(words, kind, fields):
    [message] = main.read_command(words)
    assert isinstance(message, kind)
    assert {name: getattr(message, name) for name in fields} == fields


@pytest.mark.parametrize("words", [["--decide", "talk_1", "maybe"], ["--change", "talk_1", " "]])
def test_a_wrong_command_is_refused(words):
    with pytest.raises(SystemExit):
        main.read_command(words)


def test_the_program_shows_the_answer(folder, monkeypatch, capsys):  # noqa: F811
    monkeypatch.chdir(folder)
    monkeypatch.setattr("sys.argv", ["meetup-talks"])
    main.main()
    shown = capsys.readouterr().out
    assert shown.count("waiting for approval") == 3
    assert "@Coordinator -> @Writer: WritePoints" in shown


def test_the_comparison_counts_the_same_decisions(fake, capsys):  # noqa: F811
    fake.review = Review(decision="fits", reason="it is useful")
    compare.main()
    # fits is right for two talks, and the 45-minute rule corrects two others
    assert "4 of 6 decisions are the same" in capsys.readouterr().out
