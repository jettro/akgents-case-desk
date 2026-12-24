# src/case_desk/server.py
from pathlib import Path

import uvicorn
from akgentic.infra import CommunitySettings, TierServices, create_app, wire_community
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from case_desk.cases import Case, load_cases
from case_desk.team import has_changed

DATA = Path("data/server")


class Desk(BaseModel):
    team_id: str
    cases: list[Case]


def open_desk(services: TierServices) -> str:
    services.catalog.import_namespace_yaml(Path("team.yaml").read_text())
    saved = services.event_store.list_teams()
    if not saved:
        return str(services.team_service.create_team("case-desk", user_id="anonymous").team_id)
    if has_changed(saved[0], services.catalog.load_team("case-desk")):
        print(f"This team is older than team.yaml. Delete {DATA} to start a new team.")
    services.team_service.restore_team(saved[0].team_id)
    return str(saved[0].team_id)


def make_app() -> FastAPI:
    settings = CommunitySettings(
        catalog_path=DATA / "catalog",
        event_store_path=DATA / "teams",
        workspaces_root=DATA / "workspaces",
        catalog_model_type_prefixes=["case_desk.case_tool."],
        cors_origins=[],
        description_model="",
        log_level="WARNING",
    )
    services = wire_community(settings)
    app = create_app(services, settings)
    team_id = open_desk(services)

    @app.get("/desk")
    def desk() -> Desk:
        return Desk(team_id=team_id, cases=list(load_cases("cases.json").values()))

    app.mount("/", StaticFiles(directory="web", html=True))
    return app


def main() -> None:
    uvicorn.run(make_app(), host="127.0.0.1", port=8000)