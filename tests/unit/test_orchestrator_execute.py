"""
TDD note: this test is written BEFORE domain/orchestrator.py exists.
Running it right now fails with a ModuleNotFoundError -- that's the
"red" step. See docs/TESTING.md for the full story of how this project
was built test-first, commit by commit.
"""
from domain.entities import Agent, ExecutionTrace, Task, ActionType, Decision, TaskStatus
from domain.orchestrator import apply_decision


def test_execute_action_marks_task_as_done():
    task = Task(id="t1", description="Send the invoice")
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.EXECUTE, reason="agent can do this directly")

    result = apply_decision(task, decision, agents=[], trace=trace)

    assert result.status == TaskStatus.DONE
    assert any("executed" in event.lower() for event in trace.events)
