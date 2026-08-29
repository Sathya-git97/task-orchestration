from domain.entities import Agent, ActionType, Decision, ExecutionTrace, Task, TaskStatus
from domain.orchestrator import apply_decision


def test_delegate_to_capable_available_agent_assigns_and_marks_in_progress():
    task = Task(id="t1", description="Translate document", required_capability="translation")
    agent = Agent(id="a1", name="Translator Bot", capabilities={"translation"}, is_available=True)
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.DELEGATE, target_agent_id="a1", reason="best fit")

    result = apply_decision(task, decision, agents=[agent], trace=trace)

    assert result.status == TaskStatus.IN_PROGRESS
    assert result.assigned_agent_id == "a1"
    assert any("delegated" in event.lower() for event in trace.events)
