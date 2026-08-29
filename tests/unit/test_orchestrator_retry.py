from domain.entities import ActionType, Decision, ExecutionTrace, RetryPolicy, Task, TaskStatus
from domain.orchestrator import apply_decision


def test_retry_within_max_attempts_increments_attempts_and_returns_to_pending():
    task = Task(id="t1", description="Flaky task", retry_policy=RetryPolicy(max_attempts=3))
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.RETRY, reason="transient failure")

    result = apply_decision(task, decision, agents=[], trace=trace)

    assert result.attempts == 1
    assert result.status == TaskStatus.PENDING
    assert any("retry" in event.lower() for event in trace.events)


def test_retry_exceeding_max_attempts_escalates_instead():
    task = Task(
        id="t1",
        description="Flaky task",
        attempts=2,
        retry_policy=RetryPolicy(max_attempts=3),
    )
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.RETRY, reason="transient failure")

    # this is the 3rd attempt (2 -> 3), which equals max_attempts -> should escalate
    result = apply_decision(task, decision, agents=[], trace=trace)

    assert result.status == TaskStatus.ESCALATED
    assert any("max" in event.lower() and "attempt" in event.lower() for event in trace.events)
