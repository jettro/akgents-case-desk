# src/case_desk/team.py
from pathlib import Path
from tempfile import TemporaryDirectory

from akgentic.catalog import Catalog, YamlEntryRepository, set_allowed_prefixes
from akgentic.core import ActorSystem
from akgentic.team import (
    Process,
    TeamCard,
    TeamManager,
    TeamRuntime,
    YamlEventStore,
    hash_agent_card,
)

set_allowed_prefixes(["case_desk.case_tool."])


def load_team_card(team_file: Path) -> TeamCard:
    with TemporaryDirectory() as folder:
        catalog = Catalog(YamlEntryRepository(Path(folder)))
        entries = catalog.import_namespace_yaml(team_file.read_text())
        return catalog.load_team(entries[0].namespace)


def has_changed(saved: Process, card: TeamCard) -> bool:
    old = {ref.card_hash for ref in saved.agent_cards}
    return old != {hash_agent_card(agent) for agent in card.agent_cards.values()}


def open_team(
    system: ActorSystem, data: Path, team_file: Path = Path("team.yaml")
) -> tuple[TeamManager, TeamRuntime]:
    card = load_team_card(team_file)
    store = YamlEventStore(data)
    manager = TeamManager(actor_system=system, event_store=store)
    saved = store.list_teams()
    if saved:
        if has_changed(saved[0], card):
            print(f"This team is older than {team_file}. Delete {data} to start a new team.")
        team_id = saved[0].team_id
        manager.stop_team(team_id)  # after a crash, the team is still marked as running
        return manager, manager.resume_team(team_id)
    return manager, manager.create_team(card)