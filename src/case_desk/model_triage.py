# src/case_desk/model_triage.py
import logging

from akgentic.core import Akgent, BaseState

from case_desk.messages import AssessCase
from case_desk.model import TriageConfig, ask_model
from case_desk.triage import TriageAgent

logger = logging.getLogger(__name__)


class ModelTriageAgent(TriageAgent, Akgent[TriageConfig, BaseState]):
    def assess(self, case: AssessCase) -> tuple[int, str]:
        try:
            assessment = ask_model(case, self.config)
        except Exception as error:
            logger.warning("The model gave no answer, using the word list: %s", error)
            return super().assess(case)
        return assessment.priority, assessment.reason