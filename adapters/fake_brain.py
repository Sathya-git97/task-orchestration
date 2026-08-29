"""
FakeBrain: a scripted AgentBrainPort test double. Returns Decisions from
a pre-set queue, one per call to decide(). This is what lets
RunTaskUseCase be tested without any real LLM call.
"""
from typing import List

from domain.entities import Agent, Decision, Task
from ports.agent_brain_port import AgentBrainPort


class FakeBrain(AgentBrainPort):
    def __init__(self, scripted_decisions: List[Decision]) -> None:
        self._decisions = list(scripted_decisions)
        self.calls = 0

    def decide(self, task: Task, agents: List[Agent]) -> Decision:
        self.calls += 1
        if not self._decisions:
            raise AssertionError("FakeBrain ran out of scripted decisions")
        return self._decisions.pop(0)
