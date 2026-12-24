# src/case_desk/person.py
from akgentic.core import ActorAddress, Akgent, BaseConfig, BaseState

from case_desk.messages import CaseHandled


class PersonAgent(Akgent[BaseConfig, BaseState]):
    def receiveMsg_CaseHandled(self, message: CaseHandled, sender: ActorAddress) -> None:
        """Nothing to do: the web page shows every message to this seat."""