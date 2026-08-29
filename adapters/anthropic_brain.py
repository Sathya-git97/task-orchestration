"""
AnthropicBrain: a real AgentBrainPort adapter backed by the Anthropic
API. Asks the model to choose an action as structured JSON, then parses
that into a domain Decision. Import of `anthropic` is deferred so the
rest of the codebase and all tests never need the package installed.
"""
import json
import os
from typing import List

from domain.entities import Agent, ActionType, Decision, Task
from ports.agent_brain_port import AgentBrainPort

DEFAULT_MODEL = "claude-sonnet-4-6"

_SYSTEM_INSTRUCTIONS = """You are the decision-making brain for a task orchestrator.
Given a task and a list of available agents, respond with ONLY a JSON object
(no prose, no markdown fences) of the form:
{"action": "execute|delegate|retry|escalate|stop", "target_agent_id": "<id or null>", "reason": "<short reason>"}
"""


class AnthropicBrain(AgentBrainPort):
    def __init__(self, api_key: str | None = None, model: str = DEFAULT_MODEL) -> None:
        try:
            import anthropic
        except ImportError as exc:
            raise ImportError(
                "The 'anthropic' package is required to use AnthropicBrain. "
                "Install it with: pip install anthropic"
            ) from exc

        resolved_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not resolved_key:
            raise ValueError("No API key provided. Pass api_key= or set ANTHROPIC_API_KEY.")

        self._client = anthropic.Anthropic(api_key=resolved_key)
        self._model = model

    def decide(self, task: Task, agents: List[Agent]) -> Decision:
        agent_summaries = [
            {"id": a.id, "name": a.name, "capabilities": sorted(a.capabilities), "available": a.is_available}
            for a in agents
        ]
        prompt = (
            f"Task: {task.description}\n"
            f"Required capability: {task.required_capability}\n"
            f"Attempts so far: {task.attempts}\n"
            f"Available agents: {json.dumps(agent_summaries)}\n"
        )

        response = self._client.messages.create(
            model=self._model,
            max_tokens=256,
            system=_SYSTEM_INSTRUCTIONS,
            messages=[{"role": "user", "content": prompt}],
        )
        raw_text = "".join(block.text for block in response.content if block.type == "text")

        parsed = json.loads(raw_text)
        return Decision(
            action=ActionType(parsed["action"]),
            target_agent_id=parsed.get("target_agent_id"),
            reason=parsed.get("reason", ""),
        )
