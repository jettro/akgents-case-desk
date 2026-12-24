from pydantic import BaseModel


class Case(BaseModel):
    case_id: str
    description: str


CASES = {
    case.case_id: case
    for case in [
        Case(case_id="case_1", description="The coffee machine on the second floor is broken"),
        Case(case_id="case_2", description="Urgent: the mail server is down for the whole company"),
        Case(case_id="case_3", description="My laptop needs a new battery"),
        Case(case_id="case_4", description="Not urgent: the meeting room needs a new whiteboard"),
        Case(case_id="case_5", description="Nobody in the company can log in since this morning"),
    ]
}
