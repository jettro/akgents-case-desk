import logging

from case_desk.model import ask_model
from case_desk.triage import TriageAgent

logger = logging.getLogger(__name__)


class ModelTriageAgent(TriageAgent):
    def assess(self, description: str) -> tuple[int, str]:
        try:
            assessment = ask_model(description)
        except Exception as error:
            logger.warning("The model gave no answer, using the word list: %s", error)
            return super().assess(description)
        return assessment.priority, assessment.reason
