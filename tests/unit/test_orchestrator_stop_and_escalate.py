from domain.entities import ActionType, Decision, ExecutionTrace, Task, TaskStatus
from domain.orchestrator import apply_decision


def test_stop_action_marks_task_failed():
    task = Task(id="t1", description="Task that can't be completed")
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.STOP, reason="no viable path to completion")

    result = apply_decision(task, decision, agents=[], trace=trace)

    assert result.status == TaskStatus.FAILED
    assert any("stopped" in event.lower() for event in trace.events)
    assert any("no viable path" in event.lower() for event in trace.events)


def test_escalate_action_marks_task_escalated():
    task = Task(id="t1", description="Needs a human")
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.ESCALATE, reason="requires human judgment")

    result = apply_decision(task, decision, agents=[], trace=trace)

    assert result.status == TaskStatus.ESCALATED
    assert any("requires human judgment" in event.lower() for event in trace.events)
