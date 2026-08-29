"""
Domain entities and value objects for the Agent Task Orchestrator.

This module has zero dependency on any LLM SDK. The state machine that
decides what happens to a Task is pure and deterministic -- that's what
makes it so testable, and it's the whole point of this project.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Set


class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    FAILED = "failed"
    ESCALATED = "escalated"


class ActionType(Enum):
    EXECUTE = "execute"
    DELEGATE = "delegate"
    RETRY = "retry"
    ESCALATE = "escalate"
    STOP = "stop"


@dataclass
class Agent:
    id: str
    name: str
    capabilities: Set[str] = field(default_factory=set)
    is_available: bool = True

    def can_handle(self, required_capability: Optional[str]) -> bool:
        if required_capability is None:
            return self.is_available
        return self.is_available and required_capability in self.capabilities


@dataclass
class RetryPolicy:
    max_attempts: int = 3

    def allows_another_attempt(self, attempts_so_far: int) -> bool:
        return attempts_so_far < self.max_attempts


@dataclass
class Task:
    id: str
    description: str
    required_capability: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    attempts: int = 0
    assigned_agent_id: Optional[str] = None
    retry_policy: RetryPolicy = field(default_factory=RetryPolicy)

    def is_terminal(self) -> bool:
        return self.status in (TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.ESCALATED)


@dataclass
class Decision:
    """What the 'brain' (LLM or otherwise) wants to happen next."""
    action: ActionType
    target_agent_id: Optional[str] = None
    reason: str = ""


@dataclass
class ExecutionTrace:
    """An audit log of everything that happened while running a Task."""
    task_id: str
    events: List[str] = field(default_factory=list)

    def log(self, event: str) -> None:
        self.events.append(event)
