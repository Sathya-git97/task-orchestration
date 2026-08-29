"""
Orchestrator domain service: the core decision state machine.

`apply_decision` takes a Task and a Decision (produced by an
AgentBrainPort adapter -- an LLM or otherwise) and returns the updated
Task, applying business-rule guardrails along the way. The brain
*proposes*, the orchestrator *disposes* -- an LLM saying "delegate to
agent X" does not mean agent X actually gets the task if agent X isn't
capable or available; the orchestrator enforces that.

Refactor note: originally this was a single long if/elif chain (see git
history). Once all five actions were green, it was extracted into one
handler function per action plus a dispatch table, purely to improve
readability -- no behavioral change, and the full test suite stayed
green throughout the refactor.
"""
from typing import Callable, Dict, List, Optional

from domain.entities import Agent, ActionType, Decision, ExecutionTrace, Task, TaskStatus


def apply_decision(task: Task, decision: Decision, agents: List[Agent], trace: ExecutionTrace) -> Task:
    handler = _HANDLERS.get(decision.action)
    if handler is None:
        raise NotImplementedError(f"Action {decision.action} not yet implemented")
    return handler(task, decision, agents, trace)


def _handle_execute(task: Task, decision: Decision, agents: List[Agent], trace: ExecutionTrace) -> Task:
    task.status = TaskStatus.DONE
    trace.log(f"Task '{task.id}' executed successfully.")
    return task


def _handle_delegate(task: Task, decision: Decision, agents: List[Agent], trace: ExecutionTrace) -> Task:
    target = _find_agent(agents, decision.target_agent_id)

    if target is not None and target.can_handle(task.required_capability):
        task.assigned_agent_id = target.id
        task.status = TaskStatus.IN_PROGRESS
        trace.log(f"Task '{task.id}' delegated to agent '{target.id}'.")
        return task

    trace.log(f"Delegation failed for task '{task.id}': no suitable agent found. Escalating.")
    task.status = TaskStatus.ESCALATED
    return task


def _handle_retry(task: Task, decision: Decision, agents: List[Agent], trace: ExecutionTrace) -> Task:
    task.attempts += 1
    if task.retry_policy.allows_another_attempt(task.attempts):
        task.status = TaskStatus.PENDING
        trace.log(f"Task '{task.id}' will retry (attempt {task.attempts}).")
    else:
        task.status = TaskStatus.ESCALATED
        trace.log(f"Task '{task.id}' escalated: max attempts reached.")
    return task


def _handle_escalate(task: Task, decision: Decision, agents: List[Agent], trace: ExecutionTrace) -> Task:
    task.status = TaskStatus.ESCALATED
    trace.log(f"Task '{task.id}' escalated: {decision.reason}")
    return task


def _handle_stop(task: Task, decision: Decision, agents: List[Agent], trace: ExecutionTrace) -> Task:
    task.status = TaskStatus.FAILED
    trace.log(f"Task '{task.id}' stopped: {decision.reason}")
    return task


def _find_agent(agents: List[Agent], agent_id: Optional[str]) -> Optional[Agent]:
    for agent in agents:
        if agent.id == agent_id:
            return agent
    return None


_HANDLERS: Dict[ActionType, Callable[[Task, Decision, List[Agent], ExecutionTrace], Task]] = {
    ActionType.EXECUTE: _handle_execute,
    ActionType.DELEGATE: _handle_delegate,
    ActionType.RETRY: _handle_retry,
    ActionType.ESCALATE: _handle_escalate,
    ActionType.STOP: _handle_stop,
}
