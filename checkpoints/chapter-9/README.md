# Meetup talks

A small team of agents that helps the organisers of a meetup to answer talk proposals. A
reviewer decides if a talk fits, a writer makes points for the answer, and a coordinator keeps
track. Nothing is final before an organiser approves it, and nothing is sent to a speaker.

## Set up

You need [uv](https://docs.astral.sh/uv/) and a file `.env` in this folder with your
`OPENAI_API_KEY`. The model is set in `team.yaml`.

    uv sync

## Use it

Put your proposals in `proposals.json`. The text goes to the model provider, so leave out names
and email addresses.

    uv run --env-file .env meetup-talks                  # handle all proposals
    uv run --env-file .env meetup-talks talk_1           # handle one proposal
    uv run --env-file .env meetup-talks --change talk_1 "Ask for a live demo"
    uv run --env-file .env meetup-talks --decide talk_1 "needs a change"
    uv run --env-file .env meetup-talks --approve talk_1

A decision is `fits`, `needs a change` or `doesn't fit`. A new comment or decision always needs
a new approval. If the status is `waiting for a person`, the model gave no answer: handle the
proposal again, or choose a decision yourself.

The team remembers its answers in `data/terminal`. After a change in `team.yaml` or in a
proposal's text, handle the proposal again. For a change in `team.yaml` you first have to delete
`data/terminal`, and that also deletes the approvals.

## Test it

    uv run pytest                                        # the rules, without a model
    uv run --env-file .env meetup-compare                # the model against our own decisions

The comparison uses `our_decisions.json`. Talks 1 to 3 are our own examples; talks 4 to 6 are
invented, so check those decisions.
