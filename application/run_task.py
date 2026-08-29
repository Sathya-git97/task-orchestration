"""
RunTaskUseCase: application-layer orchestration loop.

Repeatedly asks the AgentBrainPort what to do next and feeds the result
through the domain's apply_decision() until the task reaches a terminal
status (DONE, FAILED, ESCALATED) or a max_iterations safety cap is hit --
guarding against a misbehaving brain that never converges.
"""
from typing import List

from domain.entities import Agent, ExecutionTrace, Task, TaskStatus
from domain.orchestrator import apply_decision
from ports.agent_brain_port import AgentBrainPort

DEFAULT_MAX_ITERATIONS = 10


class RunTaskUseCase:
    def __init__(self, brain: AgentBrainPort, agents: List[Agent]) -> None:
        self._brain = brain
        self._agents = agents

    def execute(self, task: Task, max_iterations: int = DEFAULT_MAX_ITERATIONS) -> ExecutionTrace:
        trace = ExecutionTrace(task_id=task.id)
        iterations = 0

        while not task.is_terminal():
            if iterations >= max_iterations:
                task.status = TaskStatus.ESCALATED
                trace.log(f"Task '{task.id}' escalated: max iterations ({max_iterations}) reached.")
                break

            decision = self._brain.decide(task, self._agents)
            apply_decision(task, decision, self._agents, trace)
            iterations += 1

        return trace
