# src/case_desk/cases.py
from pathlib import Path

from akgentic.core import BaseConfig
from pydantic import BaseModel, TypeAdapter


class Case(BaseModel):
    case_id: str
    description: str
    notes: list[str] = []


CASE_LIST = TypeAdapter(list[Case])


class CaseConfig(BaseConfig):
    cases_file: str = "cases.json"


def load_cases(cases_file: str) -> dict[str, Case]:
    cases = CASE_LIST.validate_json(Path(cases_file).read_bytes())
    return {case.case_id: case for case in cases}


def save_cases(cases_file: str, cases: dict[str, Case]) -> None:
    new_file = Path(f"{cases_file}.new")
    new_file.write_bytes(CASE_LIST.dump_json(list(cases.values()), indent=2))
    new_file.replace(cases_file)