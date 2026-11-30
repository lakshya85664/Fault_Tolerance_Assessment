
import json
from pathlib import Path

from agents import PrimaryWorker, BackupWorker, Validator
from coordinator import Coordinator
from task_models import Task


OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)


def run_scenario(title, task):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)

    coordinator = Coordinator(
        primary=PrimaryWorker(),
        backup=BackupWorker(),
        validator=Validator(),
        max_retries=2,
    )

    result = coordinator.process_task(task)

    print("\nFINAL RESULT:")
    print(json.dumps(result, indent=4))

    print("\nWORKFLOW EVENTS:")
    for event in coordinator.events:
        print(json.dumps(event, indent=4))

    return {
        "scenario": title,
        "result": result,
        "events": coordinator.events,
        "messages": [
            message.to_dict()
            for message in coordinator.messages
        ],
    }


def main():
    scenarios = [
        (
            "SCENARIO 1 - PRIMARY SUCCESS",
            Task("DEMO-01", 10, fail_primary=False),
        ),
        (
            "SCENARIO 2 - TRANSIENT PRIMARY FAILURE",
            Task("DEMO-02", 15),
        ),
        (
            "SCENARIO 3 - BACKUP RECOVERY",
            Task("DEMO-03", 20, primary_fail_always=True),
        ),
        (
            "SCENARIO 4 - TOTAL RECOVERY FAILURE",
            Task(
                "DEMO-04",
                25,
                primary_fail_always=True,
                fail_backup=True,
            ),
        ),
                (
            "SCENARIO 5 - INVALID BACKUP RESULT",
            Task(
                "DEMO-05",
                30,
                primary_fail_always=True,
                invalid_backup=True,
            ),
        ),
    ]

    evidence = []

    for title, task in scenarios:
        evidence.append(run_scenario(title, task))

    evidence_path = OUTPUT_DIR / "fault_tolerance_evidence.json"

    with evidence_path.open("w", encoding="utf-8") as file:
        json.dump(evidence, file, indent=4)

    print("\n" + "=" * 65)
    print("DEMONSTRATION SUMMARY")
    print("=" * 65)

    for item in evidence:
        print(
            f"{item['scenario']}: "
            f"{item['result']['status']}"
        )

    print(f"\nEvidence saved to: {evidence_path}")


if __name__ == "__main__":
    main()
