from adapters.fake_brain import FakeBrain
from application.run_task import RunTaskUseCase
from domain.entities import ActionType, Decision, Task, TaskStatus


def test_run_task_executes_single_decision_loop_to_completion():
    task = Task(id="t1", description="Send the invoice")
    brain = FakeBrain([Decision(action=ActionType.EXECUTE)])
    use_case = RunTaskUseCase(brain=brain, agents=[])

    trace = use_case.execute(task)

    assert task.status == TaskStatus.DONE
    assert brain.calls == 1
    assert len(trace.events) == 1


def test_run_task_loops_until_terminal_status_across_multiple_decisions():
    task = Task(id="t1", description="Flaky task")
    brain = FakeBrain(
        [
            Decision(action=ActionType.RETRY, reason="first failure"),
            Decision(action=ActionType.RETRY, reason="second failure"),
            Decision(action=ActionType.EXECUTE),
        ]
    )
    use_case = RunTaskUseCase(brain=brain, agents=[])

    trace = use_case.execute(task)

    assert task.status == TaskStatus.DONE
    assert brain.calls == 3
    assert len(trace.events) == 3


def test_run_task_stops_and_escalates_after_max_iterations_safety_cap():
    task = Task(id="t1", description="Never-ending task")
    # brain always wants to retry, but retry_policy would eventually escalate
    # anyway -- this test forces the iteration safety cap itself by using a
    # generous retry_policy and a small max_iterations.
    task.retry_policy.max_attempts = 100
    brain = FakeBrain([Decision(action=ActionType.RETRY, reason="keep trying")] * 3)
    use_case = RunTaskUseCase(brain=brain, agents=[])

    trace = use_case.execute(task, max_iterations=3)

    assert task.status == TaskStatus.ESCALATED
    assert any("max iterations" in event.lower() for event in trace.events)
