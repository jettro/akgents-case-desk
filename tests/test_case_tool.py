# tests/test_case_tool.py
import pytest
from akgentic.tool import RetriableError

from case_desk.case_tool import CaseTool
from case_desk.cases import Case, load_cases, save_cases


@pytest.fixture
def cases_file(tmp_path):
    path = str(tmp_path / "cases.json")
    save_cases(path, {"case_1": Case(case_id="case_1", description="The door is stuck")})
    return path


def test_a_note_is_saved_and_can_be_read(cases_file):
    read_case, add_note = CaseTool(cases_file=cases_file).get_tools()
    add_note("case_1", "Same door as last week")
    assert load_cases(cases_file)["case_1"].notes == ["Same door as last week"]
    assert "Same door as last week" in read_case("case_1")


def test_an_unknown_case_tells_the_model_what_does_exist(cases_file):
    read_case, _ = CaseTool(cases_file=cases_file).get_tools()
    with pytest.raises(RetriableError, match="Use one of: case_1"):
        read_case("case_99")