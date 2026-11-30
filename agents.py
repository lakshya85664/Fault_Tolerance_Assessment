
from task_models import Task


class Agent:
    """Base interface for all agents."""

    name = "agent"

    def run(self, task: Task, attempt: int) -> dict:
        raise NotImplementedError(
            "Agent subclasses must implement run()"
        )


class PrimaryWorker(Agent):
    """Main worker that processes tasks and can simulate a fault."""

    name = "primary"

    def run(self, task: Task, attempt: int) -> dict:
        if task.fail_primary:
            if task.primary_fail_always or attempt == 1:
                raise RuntimeError(
                    f"Simulated primary-agent fault on attempt {attempt}"
                )

        return {
            "task_id": task.task_id,
            "result": task.value * 2,
            "agent": self.name,
        }


class BackupWorker(Agent):
    """Backup worker that recovers tasks after primary failure."""

    name = "backup"

    def run(self, task: Task, attempt: int) -> dict:
        if task.fail_backup:
            raise RuntimeError("Simulated backup-agent fault")

        result = task.value * 2

        if task.invalid_backup:
            result = -1

        return {
            "task_id": task.task_id,
            "result": result,
            "agent": self.name,
        }


class Validator(Agent):
    """Validates the final result before success is reported."""

    name = "validator"

    def run(
        self,
        task: Task,
        attempt: int,
        result: dict,
    ) -> dict:
        valid = (
            isinstance(result, dict)
            and result.get("task_id") == task.task_id
            and result.get("result") == task.value * 2
        )

        return {
            "valid": valid,
            "reason": (
                "accepted" if valid else "invalid result"
            ),
        }

