
import pytest

from agents import (
    PrimaryWorker,
    BackupWorker,
    Validator,
)
from coordinator import Coordinator
from task_models import Task


@pytest.fixture
def coordinator():
    return Coordinator(
        primary=PrimaryWorker(),
        backup=BackupWorker(),
        validator=Validator(),
        max_retries=2,
    )


def test_tc01_primary_succeeds(coordinator):
    task = Task(
        task_id="TC-01",
        value=10,
        fail_primary=False,
    )

    result = coordinator.process_task(task)

    assert result["status"] == "success"
    assert result["result"] == 20
    assert result["agent"] == "primary"


def test_tc02_transient_primary_fault(coordinator):
    task = Task(
        task_id="TC-02",
        value=15,
        fail_primary=True,
    )

    result = coordinator.process_task(task)

    assert result["status"] == "success"
    assert result["result"] == 30
    assert coordinator.task_states["TC-02"]["primary_attempts"] == 2

    retries = [
        event for event in coordinator.events
        if event["event"] == "retry"
    ]
    assert len(retries) == 1


def test_tc03_primary_retry_exhaustion(coordinator):
    task = Task(
        task_id="TC-03",
        value=20,
        primary_fail_always=True,
    )

    result = coordinator.process_task(task)

    assert result["status"] == "recovered_success"
    assert result["result"] == 40
    assert result["agent"] == "backup"

    failures = [
        event for event in coordinator.events
        if event["event"] == "primary_failure"
    ]
    assert len(failures) == 2


def test_tc04_backup_recovery(coordinator):
    task = Task(
        task_id="TC-04",
        value=25,
        primary_fail_always=True,
    )

    result = coordinator.process_task(task)

    assert result["status"] == "recovered_success"
    assert result["result"] == 50

    handoffs = [
        event for event in coordinator.events
        if event["event"] == "handoff"
    ]
    assert len(handoffs) == 1


def test_tc05_invalid_backup_result(coordinator):
    task = Task(
        task_id="TC-05",
        value=30,
        primary_fail_always=True,
        invalid_backup=True,
    )

    result = coordinator.process_task(task)

    assert result["status"] == "failed"
    assert result["reason"] == "result validation failed"
    assert result["validation"]["valid"] is False

    failures = [
        event for event in coordinator.events
        if event["event"] == "final_failure"
    ]
    assert len(failures) == 1


def test_tc06_total_failure(coordinator):
    task = Task(
        task_id="TC-06",
        value=35,
        primary_fail_always=True,
        fail_backup=True,
    )

    result = coordinator.process_task(task)

    assert result["status"] == "failed"
    assert result["reason"] == "all recovery paths failed"
    assert "backup_error" in result


def test_tc07_event_inspection(coordinator):
    task = Task(
        task_id="TC-07",
        value=40,
        primary_fail_always=True,
    )

    coordinator.process_task(task)

    event_types = {
        event["event"] for event in coordinator.events
    }

    assert "delegation" in event_types
    assert "primary_failure" in event_types
    assert "retry" in event_types
    assert "handoff" in event_types
    assert "validation" in event_types
    assert "completed" in event_types

    assert len(coordinator.messages) > 0


def test_tc08_context_continuity(coordinator):
    task = Task(
        task_id="TC-08",
        value=45,
        primary_fail_always=True,
    )

    result = coordinator.process_task(task)

    assert result["status"] == "recovered_success"

    handoff = next(
        event for event in coordinator.events
        if event["event"] == "handoff"
    )

    assert handoff["preserved_context"]["task_id"] == "TC-08"
    assert handoff["preserved_context"]["value"] == 45

    backup_message = next(
        message for message in coordinator.messages
        if message.receiver == "backup"
    )

    assert backup_message.task_id == "TC-08"
    assert backup_message.payload["task_id"] == "TC-08"
    assert backup_message.payload["value"] == 45
