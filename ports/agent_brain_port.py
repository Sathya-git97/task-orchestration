"""
AgentBrainPort: the boundary between the orchestration loop and whatever
decides what to do next with a task -- an LLM, a rules engine, or (in
tests) a fully scripted fake. RunTaskUseCase depends only on this
abstraction.
"""
from abc import ABC, abstractmethod
from typing import List

from domain.entities import Agent, Decision, Task


class AgentBrainPort(ABC):
    @abstractmethod
    def decide(self, task: Task, agents: List[Agent]) -> Decision:
        """Given the current task state and available agents, decide the next action."""
        raise NotImplementedError
