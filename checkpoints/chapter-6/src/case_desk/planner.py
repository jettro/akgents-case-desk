import logging

from akgentic.agent import BaseAgent
from akgentic.core import ActorAddress
from pydantic import BaseModel, Field

from case_desk.messages import MakePlan, PlanMade

logger = logging.getLogger(__name__)

PLANNER_PROMPT = """You make plans for the people of a support desk.

Give two to four short steps. Each step is something a person can do today.
Use only facts from the case and its notes. If you need to know more, make a step
to find it out.
"""


class Plan(BaseModel):
    steps: list[str] = Field(default=[], description="The steps, in order")


class PlannerAgent(BaseAgent):
    def receiveMsg_MakePlan(self, message: MakePlan, sender: ActorAddress) -> None:
        try:
            plan = self.act(message, Plan)
        except Exception as error:
            logger.warning("The model made no plan: %s", error)
            plan = Plan()
        self.send(sender, PlanMade(case_id=message.case_id, steps=plan.steps))
