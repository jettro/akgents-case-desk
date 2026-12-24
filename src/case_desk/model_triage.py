# src/case_desk/model_triage.py
import logging

from case_desk.case_tool import CaseTool
from case_desk.messages import AssessCase
from case_desk.model import ask_model
from case_desk.triage import TriageAgent

logger = logging.getLogger(__name__)


class ModelTriageAgent(TriageAgent):
    def assess(self, case: AssessCase) -> tuple[int, str]:
        tool = CaseTool(cases_file=self.config.cases_file)
        try:
            assessment = ask_model(case, [tool])
        except Exception as error:
            logger.warning("The model gave no answer, using the word list: %s", error)
            return super().assess(case)
        return assessment.priority, assessment.reason