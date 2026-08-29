from domain.entities import Agent, ActionType, Decision, ExecutionTrace, Task, TaskStatus
from domain.orchestrator import apply_decision


def test_delegate_to_agent_lacking_capability_auto_escalates():
    task = Task(id="t1", description="Translate document", required_capability="translation")
    unqualified_agent = Agent(id="a1", name="Support Bot", capabilities={"support"}, is_available=True)
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.DELEGATE, target_agent_id="a1")

    result = apply_decision(task, decision, agents=[unqualified_agent], trace=trace)

    assert result.status == TaskStatus.ESCALATED
    assert result.assigned_agent_id is None
    assert any("escalat" in event.lower() for event in trace.events)


def test_delegate_to_unavailable_agent_auto_escalates():
    task = Task(id="t1", description="Translate document", required_capability="translation")
    busy_agent = Agent(id="a1", name="Translator Bot", capabilities={"translation"}, is_available=False)
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.DELEGATE, target_agent_id="a1")

    result = apply_decision(task, decision, agents=[busy_agent], trace=trace)

    assert result.status == TaskStatus.ESCALATED


def test_delegate_to_nonexistent_agent_auto_escalates():
    task = Task(id="t1", description="Translate document")
    trace = ExecutionTrace(task_id="t1")
    decision = Decision(action=ActionType.DELEGATE, target_agent_id="does-not-exist")

    result = apply_decision(task, decision, agents=[], trace=trace)

    assert result.status == TaskStatus.ESCALATED
