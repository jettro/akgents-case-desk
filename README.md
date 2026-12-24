# Case desk

This is the sample project for the tutorial
[Build an agent team with Akgents](https://coenradie.com/tutorials/akgents-introduction/).

In the tutorial you start with an empty folder and build a small support desk: a
team of agents that reads a case, decides how urgent it is and proposes what to do.
The team is built with [Akgents](https://github.com/b12consulting/akgentic-framework),
a Python framework for teams of agents.

Use this project to compare it with your own version, or when you get stuck. You
learn the most when you write the code yourself.

The code is now at the end of **chapter 5**, "Give your agent a tool".

The folder `checkpoints` contains the complete project at the end of each chapter, from
chapter 2 on. Each one is a separate project with its own `pyproject.toml`.

## Run it

You need [uv](https://docs.astral.sh/uv/) and an API key from OpenAI. Create a file
`.env` with your key. Git ignores this file.

```text
OPENAI_API_KEY=your-key
```

Then handle one case, or leave out `case_6` to handle all of them:

```bash
uv run --env-file .env case-desk case_6
```

This calls a model, which costs a small amount of money. The tests don't need a
key:

```bash
uv run pytest
```

The team is saved in the folder `data`. Delete that folder to start with a new team.
