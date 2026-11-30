
from typing import Any

from agents import PrimaryWorker, BackupWorker, Validator
from task_models import Task, Message


class Coordinator:
    """Coordinates task execution, retries, handoff, and recovery."""

    name = "coordinator"

    def __init__(
        self,
        primary: PrimaryWorker,
        backup: BackupWorker,
        validator: Validator,
        max_retries: int = 2,
    ):
        if isinstance(max_retries, bool) or not isinstance(max_retries, int):
            raise ValueError("max_retries must be an integer")

        if max_retries < 1:
            raise ValueError("max_retries must be at least 1")

        self.primary = primary
        self.backup = backup
        self.validator = validator
        self.max_retries = max_retries

        # Coordinator owns task state independently of workers.
        self.task_states: dict[str, dict[str, Any]] = {}

        # Inspectable event history.
        self.events: list[dict[str, Any]] = []

        # Structured messages exchanged between agents.
        self.messages: list[Message] = []

    def log(self, event: str, **data) -> None:
        """Record a workflow event."""
        record = {
            "event": event,
            **data,
        }
        self.events.append(record)

    def send(self, message: Message) -> None:
        """Record a structured agent message."""
        self.messages.append(message)

        self.log(
            "message",
            task_id=message.task_id,
            sender=message.sender,
            receiver=message.receiver,
            status=message.status,
            attempt=message.attempt,
            payload=message.payload,
        )

    def validate_and_finish(
        self,
        task: Task,
        result: dict,
        agent_name: str,
        attempt: int,
    ) -> dict:
        """Validate an agent result before accepting success."""

        validation = self.validator.run(
            task,
            attempt,
            result,
        )

        self.log(
            "validation",
            task_id=task.task_id,
            agent=agent_name,
            valid=validation["valid"],
            reason=validation["reason"],
        )

        if not validation["valid"]:
                self.log(
                    "final_failure",
                    task_id=task.task_id,
                    agent=agent_name,
                    reason="result validation failed",
                )

                return {
                    "task_id": task.task_id,
                    "status": "failed",
                    "reason": "result validation failed",
                    "agent": agent_name,
                    "result": result,
                    "validation": validation,
                }

        final_status = (
            "success" if agent_name == "primary"
            else "recovered_success"
        )

        self.log(
            "completed",
            task_id=task.task_id,
            status=final_status,
            agent=agent_name,
        )

        return {
            "task_id": task.task_id,
            "status": final_status,
            "result": result["result"],
            "agent": agent_name,
            "validation": validation,
        }

    def process_task(self, task: Task) -> dict:
        """Execute a task with bounded retries and backup recovery."""

        if not isinstance(task, Task):
            raise TypeError("task must be a Task instance")

        if not task.task_id.strip():
            raise ValueError("task_id must not be empty")

        if task.task_id in self.task_states:
            raise ValueError(
                f"Task ID already processed: {task.task_id}"
            )

        # Preserve task context outside worker instances.
        self.task_states[task.task_id] = {
            "task_id": task.task_id,
            "value": task.value,
            "status": "assigned",
            "primary_attempts": 0,
            "current_agent": "primary",
        }

        self.log(
            "delegation",
            task_id=task.task_id,
            from_agent=self.name,
            to_agent=self.primary.name,
            value=task.value,
        )

        # Primary worker: bounded retry loop.
        for attempt in range(1, self.max_retries + 1):
            self.task_states[task.task_id]["status"] = "running"
            self.task_states[task.task_id]["primary_attempts"] = attempt

            self.send(
                Message(
                    task_id=task.task_id,
                    sender=self.name,
                    receiver=self.primary.name,
                    status="delegated",
                    attempt=attempt,
                    payload={"value": task.value},
                )
            )

            try:
                result = self.primary.run(task, attempt)

                self.log(
                    "primary_success",
                    task_id=task.task_id,
                    attempt=attempt,
                )

                final = self.validate_and_finish(
                    task,
                    result,
                    self.primary.name,
                    attempt,
                )

                self.task_states[task.task_id]["status"] = final["status"]
                return final

            except Exception as exc:
                self.log(
                    "primary_failure",
                    task_id=task.task_id,
                    attempt=attempt,
                    error=str(exc),
                )

                self.send(
                    Message(
                        task_id=task.task_id,
                        sender=self.primary.name,
                        receiver=self.name,
                        status="failed",
                        attempt=attempt,
                        payload={"error": str(exc)},
                    )
                )

                if attempt < self.max_retries:
                    self.log(
                        "retry",
                        task_id=task.task_id,
                        next_attempt=attempt + 1,
                    )

        # Primary retries exhausted: hand off to backup.
        self.task_states[task.task_id]["status"] = "handoff"
        self.task_states[task.task_id]["current_agent"] = self.backup.name

        self.log(
            "handoff",
            task_id=task.task_id,
            from_agent=self.primary.name,
            to_agent=self.backup.name,
            preserved_context={
                "task_id": task.task_id,
                "value": task.value,
            },
        )

        self.send(
            Message(
                task_id=task.task_id,
                sender=self.name,
                receiver=self.backup.name,
                status="delegated",
                attempt=1,
                payload={
                    "task_id": task.task_id,
                    "value": task.value,
                },
            )
        )

        try:
            result = self.backup.run(task, 1)

            self.log(
                "backup_success",
                task_id=task.task_id,
            )

            final = self.validate_and_finish(
                task,
                result,
                self.backup.name,
                1,
            )

            self.task_states[task.task_id]["status"] = final["status"]
            return final

        except Exception as exc:
            self.log(
                "backup_failure",
                task_id=task.task_id,
                error=str(exc),
            )

            self.send(
                Message(
                    task_id=task.task_id,
                    sender=self.backup.name,
                    receiver=self.name,
                    status="failed",
                    attempt=1,
                    payload={"error": str(exc)},
                )
            )

            final = {
                "task_id": task.task_id,
                "status": "failed",
                "reason": "all recovery paths failed",
                "primary_attempts": self.max_retries,
                "backup_error": str(exc),
            }

            self.log(
                "final_failure",
                task_id=task.task_id,
                reason=final["reason"],
            )

            self.task_states[task.task_id]["status"] = "failed"
            return final
