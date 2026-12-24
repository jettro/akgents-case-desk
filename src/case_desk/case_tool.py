# src/case_desk/case_tool.py
from collections.abc import Callable

from akgentic.tool import RetriableError, ToolCard

from case_desk.cases import Case, load_cases, save_cases


class CaseTool(ToolCard):
    cases_file: str
    allow_notes: bool = True

    def get_tools(self) -> list[Callable[..., str]]:
        cases_file = self.cases_file

        def find(cases: dict[str, Case], case_id: str) -> Case:
            if case_id not in cases:
                raise RetriableError(f"{case_id} does not exist. Use one of: {', '.join(cases)}")
            return cases[case_id]

        def read_case(case_id: str) -> str:
            """Read the description and the notes of a support case.

            Args:
                case_id: The id of the case, for example case_1.
            """
            return find(load_cases(cases_file), case_id).model_dump_json()

        def add_note(case_id: str, note: str) -> str:
            """Add a note to a support case, for the people who will work on it.

            Args:
                case_id: The id of the case that gets the note.
                note: One short sentence.
            """
            cases = load_cases(cases_file)
            find(cases, case_id).notes.append(note)
            save_cases(cases_file, cases)
            return f"The note is saved in {case_id}"

        return [read_case, add_note] if self.allow_notes else [read_case]