# Agent Task Orchestrator

A small, hexagonal-architecture (ports & adapters) Python project that
orchestrates AI-agent task delegation. An LLM (or any decision source)
*proposes* what should happen to a task; a pure, deterministic domain
service *disposes* enforcing business rules the proposer can't be
trusted to get right on its own.

## Table of contents

- [Overview](#overview)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Running the demo](#running-the-demo)
- [Running the tests](#running-the-tests)
- [Core concepts](#core-concepts)
- [Extending the system](#extending-the-system)

## Overview

Given a `Task` and a list of available `Agent`s, an `AgentBrainPort`
implementation (a real LLM call, or a scripted test double) returns a
`Decision`: one of `EXECUTE`, `DELEGATE`, `RETRY`, `ESCALATE`, or `STOP`.

The domain function `apply_decision()` then applies that decision to
the task  but it doesn't blindly trust it. It enforces guardrails:

- **DELEGATE** to an agent that doesn't exist, isn't available, or
  lacks the required capability → automatically **escalates** instead.
- **RETRY** past the task's `RetryPolicy.max_attempts` → automatically
  **escalates** instead.

This "brain proposes, orchestrator disposes" split means all of the
business logic that matters can be tested with zero network calls,
zero API keys, and zero nondeterminism  see [Running the tests](#running-the-tests).

## How it works

```mermaid
sequenceDiagram
    participant UseCase as RunTaskUseCase
    participant Brain as AgentBrainPort
    participant Domain as apply_decision()

    loop until terminal status or max_iterations
        UseCase->>Brain: decide(task, agents)
        Brain-->>UseCase: Decision(action, target_agent_id, reason)
        UseCase->>Domain: apply_decision(task, decision, agents, trace)
        Domain-->>UseCase: updated Task + ExecutionTrace event
    end
```

A `Task` starts in `PENDING` and ends in one of three terminal states:
`DONE`, `FAILED`, or `ESCALATED`. Every state transition is appended to
an `ExecutionTrace` so the full decision history is auditable.

## Architecture

The code follows a strict dependency direction  outer layers depend on
inner layers, never the reverse:

```
adapters  ──depends on──▶  ports  ◀──depends on──  application
                              ▲
                              │
                           domain
```

- **`domain/`** has zero external dependencies (no LLM SDK, no I/O). It
  is pure business logic and is the most heavily tested layer.
- **`ports/`** defines the abstract boundary (`AgentBrainPort`) that
  the application layer depends on, without knowing which adapter
  implements it.
- **`adapters/`** provides concrete implementations of ports: a
  scripted `FakeBrain` (for tests/demo) and a real `AnthropicBrain`
  (for production use).
- **`application/`** wires it together: `RunTaskUseCase` loops the
  brain's decisions through the domain until the task reaches a
  terminal status.

This means swapping `FakeBrain` for `AnthropicBrain` requires **no
changes** to `domain/` or `application/`  only a different adapter is
passed in.

## Project structure

```
domain/
  entities.py           Task, Agent, Decision, ExecutionTrace, RetryPolicy,
                         TaskStatus, ActionType — plain dataclasses/enums
  orchestrator.py        apply_decision() — the pure state machine + guardrails

ports/
  agent_brain_port.py    AgentBrainPort — decide(task, agents) -> Decision

adapters/
  fake_brain.py          Scripted AgentBrainPort test double
  anthropic_brain.py      Real LLM-backed AgentBrainPort (Anthropic API)

application/
  run_task.py             RunTaskUseCase — the orchestration loop with a
                         max-iterations safety cap

tests/unit/               12 fast, deterministic, zero-I/O tests
docs/TESTING.md            Notes on the test suite and TDD approach
demo.py                    Runnable end-to-end example
pytest.ini                 pytest configuration
requirements.txt           Dependencies
```

## Getting started

**Requirements:** Python 3.10+ (uses `X | Y` union type syntax).

```bash
git clone <this-repo>
cd agent-task-orchestrator
pip install -r requirements.txt
```

`requirements.txt` only requires `pytest` to run the test suite. The
`anthropic` package is optional and only needed if you use
`AnthropicBrain` for real LLM-backed decisions.

## Running the demo

```bash
python demo.py
```

By default this uses the scripted `FakeBrain`, so it runs immediately
with no API key or network access:

```
[info] ANTHROPIC_API_KEY not set -- using a scripted FakeBrain for this demo.

Final status: done
Assigned agent: translator-1

Execution trace:
  - Task 'task-1' delegated to agent 'translator-1'.
  - Task 'task-1' executed successfully.
```

To route decisions through a real Anthropic model instead:

```bash
pip install anthropic
export ANTHROPIC_API_KEY=sk-ant-...   # PowerShell: $env:ANTHROPIC_API_KEY = "sk-ant-..."
python demo.py
```

No code changes are needed for this  `demo.py` picks the adapter based
on whether `ANTHROPIC_API_KEY` is set, and `RunTaskUseCase` only depends
on the `AgentBrainPort` abstraction.

## Running the tests

```bash
python -m pytest -v
```

12 tests, all pure (no network calls, no LLM, no API key), running in
well under a second. The `FakeBrain` test double scripts each decision
in advance, so every branch of the state machine  delegate, retry,
escalate, stop, and the escalation guardrails  is deterministic.

| Test file                                    | Behavior covered                                                           |
| -------------------------------------------- | -------------------------------------------------------------------------- |
| `test_orchestrator_execute.py`             | `EXECUTE` marks a task `DONE`                                          |
| `test_orchestrator_delegate.py`            | `DELEGATE` assigns a capable, available agent                            |
| `test_orchestrator_delegate_escalation.py` | `DELEGATE` auto-escalates on an unsuitable/missing/unavailable agent     |
| `test_orchestrator_retry.py`               | `RETRY` increments attempts; escalates once `max_attempts` is exceeded |
| `test_orchestrator_stop_and_escalate.py`   | `STOP` → `FAILED`, `ESCALATE` → `ESCALATED`                      |
| `test_run_task_use_case.py`                | Full orchestration loop, including the max-iterations safety cap           |

## Core concepts

| Concept              | Defined in                    | Purpose                                                                      |
| -------------------- | ----------------------------- | ---------------------------------------------------------------------------- |
| `Task`             | `domain/entities.py`        | The unit of work: id, description, required capability, status, attempts     |
| `Agent`            | `domain/entities.py`        | A worker with an id, capabilities, and availability                          |
| `Decision`         | `domain/entities.py`        | What the brain proposes next: action + optional target agent + reason        |
| `ExecutionTrace`   | `domain/entities.py`        | An append-only audit log of everything that happened to a task               |
| `RetryPolicy`      | `domain/entities.py`        | Caps how many retry attempts a task gets before auto-escalation              |
| `apply_decision()` | `domain/orchestrator.py`    | Pure function: applies a`Decision` to a `Task`, enforcing guardrails     |
| `AgentBrainPort`   | `ports/agent_brain_port.py` | Abstract boundary:`decide(task, agents) -> Decision`                       |
| `RunTaskUseCase`   | `application/run_task.py`   | Loops`AgentBrainPort.decide()` + `apply_decision()` to a terminal status |

## Extending the system

**Add a new decision source (adapter):** implement `AgentBrainPort` in
a new file under `adapters/` with a `decide(task, agents) -> Decision`
method. No changes to `domain/` or `application/` are required.

**Add a new action type:** add the value to `ActionType` in
`domain/entities.py`, write a handler function in
`domain/orchestrator.py`, and register it in the `_HANDLERS` dispatch
table.

**Change retry/escalation policy:** the guardrail logic lives entirely
in `domain/orchestrator.py` (`_handle_delegate`, `_handle_retry`) and
`RetryPolicy` in `domain/entities.py` — no adapter or application code
needs to change.
