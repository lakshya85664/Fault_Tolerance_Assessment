
from dataclasses import dataclass, field
from typing import Any

@dataclass
class Task:
    """Stores task data and deterministic fault-injection settings."""

    task_id: str
    value: int
    fail_primary: bool = True
    primary_fail_always: bool = False
    fail_backup: bool = False
    invalid_backup: bool = False


@dataclass
class Message:
    """Structured message exchanged between agents."""

    task_id: str
    sender: str
    receiver: str
    status: str
    attempt: int
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert the message into a dictionary."""
        return {
            "task_id": self.task_id,
            "sender": self.sender,
            "receiver": self.receiver,
            "status": self.status,
            "attempt": self.attempt,
            "payload": self.payload,
        }
