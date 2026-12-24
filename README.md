# Case desk

This is the sample project for the tutorial
[Build an agent team with Akgents](https://coenradie.com/tutorials/akgents-introduction/).

In the tutorial you start with an empty folder and build a small support desk: a
team of agents that reads a case, decides how urgent it is and proposes what to do.
The team is built with [Akgents](https://github.com/b12consulting/akgentic-framework),
a Python framework for teams of agents.

Use this project to compare it with your own version, or when you get stuck. You
learn the most when you write the code yourself.

The code is now at the end of **chapter 8**, "Put the team on a server": the team makes a
plan for each case, waits until a person approves it, and has a web page.

The folder `checkpoints` contains the complete project at the end of each chapter, from
chapter 2 on. Each one is a separate project with its own `pyproject.toml`. The one of
chapter 9 is an example of another idea: a team that judges talks for a meetup. A coding
agent built it from `idea.md`, with the case desk as its example.

## Run it

You need [uv](https://docs.astral.sh/uv/) and an API key from OpenAI. Create a file
`.env` with your key. Git ignores this file.

```text
OPENAI_API_KEY=your-key
```

Then start the server, and open <http://localhost:8000>:

```bash
uv run --env-file .env case-desk-server
```

The server has no login, so it only listens to your own computer.

You can also use the command line. Handle one case, or leave out `case_6` to handle all of
them. Then approve the plan:

```bash
uv run --env-file .env case-desk case_6
uv run --env-file .env case-desk --approve case_6
```

Both ways call a model, which costs a small amount of money. The tests don't need a
key:

```bash
uv run pytest
```

The server and the command line each have their own team, saved in the folder `data`.
Delete that folder to start with new teams.
