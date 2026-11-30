# Fault Tolerance Assessment

## 1. Project Overview

This project implements a fault-tolerant multi-agent workflow in Python. It demonstrates how a Coordinator manages task execution, handles failures from a Primary Worker, retries failed operations, and transfers tasks to a Backup Worker when the primary recovery attempts are exhausted.

A Validator checks the worker's output before the Coordinator marks a task as successfully completed. If recovery fails or the returned result is invalid, the system produces a structured failure response.

The implementation focuses on reliability, controlled retries, backup recovery, context preservation, and workflow event tracking.

## 2. Project Objectives

- Implement a Coordinator that maintains task state independently of workers.
- Execute tasks through a Primary Worker.
- Apply bounded retries when the Primary Worker encounters an error.
- Delegate tasks to a Backup Worker after retry exhaustion.
- Preserve task context during worker handoff.
- Validate worker results before accepting completion.
- Return structured failure information when recovery is unsuccessful.
- Record workflow events and agent messages for inspection.

## 3. System Architecture

The project contains four main components:

### Coordinator
The central controller responsible for task delegation, retry management, backup handoff, task state, event logging, and final status reporting.

### Primary Worker
Attempts to execute the assigned task. If an error occurs, the Coordinator can retry the operation within the configured retry limit.

### Backup Worker
Receives the original task context when the Primary Worker exhausts its retries. It attempts to recover the task.

### Validator
Checks the worker's output, including task identity and expected result, before accepting it.

## 4. Workflow

1. The Coordinator receives a task and stores its context.
2. The Coordinator delegates the task to the Primary Worker.
3. If the Primary Worker fails, the Coordinator records the failure and retries within the configured limit.
4. If all primary attempts fail, the Coordinator transfers the task context to the Backup Worker.
5. The Backup Worker's output is passed to the Validator.
6. Valid output is marked as successful or recovered successfully.
7. Invalid output or unsuccessful recovery produces a structured failure response.
8. Workflow events and messages are recorded as evidence.

The demonstration uses a maximum of two primary attempts.

## 5. Project Structure

```text
Fault_Tolerance_Assessment/
│
├── agents.py
├── coordinator.py
├── task_models.py
├── main.py
├── fault_tolerance_demo.py
├── requirements.txt
├── .gitignore
├── README.md
│
├── tests/
│   └── test_fault_tolerance.py
│
├── outputs/
│   └── fault_tolerance_evidence.json
│
└── reports/
```

## 6. Technologies Used

- Python 3.13
- Pytest
- Python dataclasses
- Python JSON module
- Python pathlib
- Exception handling
- Multi-agent orchestration concepts

## 7. Environment Setup

Open Command Prompt and navigate to the project directory:

```cmd
cd /d E:\Tayana_Projects\Multi_Agent_Systems\Fault_Tolerance_Assessment
```

Create a virtual environment:

```cmd
python -m venv .venv
```

Activate it:

```cmd
.venv\Scripts\activate
```

Install dependencies:

```cmd
python -m pip install -r requirements.txt
```

## 8. Run the Project

Execute the demonstration:

```cmd
python main.py
```

The demonstration covers five scenarios:

| Scenario | Expected Status |
|---|---|
| Primary success | `success` |
| Transient primary failure | `success` |
| Backup recovery | `recovered_success` |
| Total recovery failure | `failed` |
| Invalid backup result | `failed` |

The demonstration saves workflow evidence to:

`outputs/fault_tolerance_evidence.json`

## 9. Run Automated Tests

Execute:

```cmd
python -m pytest -v
```

The test suite contains eight test cases:

| Test Case | Description |
|---|---|
| TC-01 | Primary Worker succeeds |
| TC-02 | Transient Primary Worker failure |
| TC-03 | Primary retry exhaustion |
| TC-04 | Backup recovery |
| TC-05 | Invalid backup result |
| TC-06 | Total recovery failure |
| TC-07 | Workflow event inspection |
| TC-08 | Task context continuity |

**Latest test result:** 8 passed.

## 10. Evidence and Logging

The Coordinator records events such as:

- Task delegation
- Primary failure
- Retry
- Backup handoff
- Backup success or failure
- Result validation
- Task completion
- Final failure

The JSON evidence file stores scenario results, workflow events, and structured agent messages. It can be inspected to understand how the system responds to different failure conditions.

## 11. Key Learning Outcomes

- Understanding fault tolerance in multi-agent systems.
- Implementing bounded retry mechanisms.
- Designing primary and backup worker strategies.
- Preserving task context across agent handoffs.
- Validating outputs before accepting results.
- Using structured events for workflow observability.
- Testing normal, recovery, and failure paths.

## 12. Reflection

During this assessment, I learned how fault tolerance can make a multi-agent system more reliable when individual agents fail during task execution. Before implementing this workflow, I understood retries and error handling mainly as individual programming techniques. Building the complete system helped me understand how these mechanisms work together in an orchestrated agent architecture.

One of the most important concepts I implemented was keeping task state under the Coordinator rather than depending on individual workers. This allowed the system to preserve the original task context and pass it to the Backup Worker when the Primary Worker exhausted its retry attempts. I also learned why retry limits are important: without bounded retries, a workflow could repeatedly execute a failing operation without making progress.

Implementing the Validator was another important learning experience. A worker returning a result does not automatically mean that the task has been completed correctly. The output must be checked before the Coordinator accepts it. The invalid backup result scenario helped demonstrate this distinction.

I tested the implementation using eight automated test cases and five demonstration scenarios. These covered normal execution, transient failures, retry exhaustion, backup recovery, invalid output, total recovery failure, event inspection, and context continuity. The tests helped verify that both successful and unsuccessful paths behaved as expected.

Overall, this project improved my understanding of error handling, agent coordination, recovery strategies, validation, and observability. It also showed me that reliable agent systems require more than successful LLM or worker execution. They need clear control flow, preserved state, bounded recovery mechanisms, and verified outputs.