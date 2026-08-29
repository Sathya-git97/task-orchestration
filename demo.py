"""
Runnable demo of the orchestration loop.

    python demo.py

Uses a scripted FakeBrain by default (no API key needed) so it runs
out of the box. Set ANTHROPIC_API_KEY to route decisions through a real
LLM instead -- no other code changes required, since RunTaskUseCase only
depends on the AgentBrainPort abstraction.
"""
import os

from adapters.fake_brain import FakeBrain
from application.run_task import RunTaskUseCase
from domain.entities import Agent, ActionType, Decision, Task


def build_brain():
    if os.environ.get("ANTHROPIC_API_KEY"):
        from adapters.anthropic_brain import AnthropicBrain

        print("[info] Using AnthropicBrain (real LLM decisions).\n")
        return AnthropicBrain()

    print(
        "[info] ANTHROPIC_API_KEY not set -- using a scripted FakeBrain for this demo.\n"
    )
    return FakeBrain(
        [
            Decision(action=ActionType.DELEGATE, target_agent_id="translator-1", reason="matches capability"),
            Decision(action=ActionType.EXECUTE, reason="translator completed the translation"),
        ]
    )


def main() -> None:
    agents = [
        Agent(id="translator-1", name="Translator Bot", capabilities={"translation"}, is_available=True),
        Agent(id="support-1", name="Support Bot", capabilities={"support"}, is_available=True),
    ]
    task = Task(id="task-1", description="Translate the welcome email to Spanish", required_capability="translation")

    brain = build_brain()
    use_case = RunTaskUseCase(brain=brain, agents=agents)
    trace = use_case.execute(task)

    print(f"Final status: {task.status.value}")
    print(f"Assigned agent: {task.assigned_agent_id}")
    print("\nExecution trace:")
    for event in trace.events:
        print(f"  - {event}")


if __name__ == "__main__":
    main()
