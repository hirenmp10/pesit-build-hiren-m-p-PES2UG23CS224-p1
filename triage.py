"""Load delivery attempts and decide what to do with each unresolved shipment."""

import csv
import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

DEFAULT_CSV = Path(__file__).with_name("p1_delivery_attempts.csv")
ATTEMPT_TIME_FORMAT = "%Y-%m-%d %H:%M"
MAX_ATTEMPTS = 4
RETRY = "Retry tomorrow"
RETURN = "Return to seller"
ESCALATE = "Escalate to support"

REQUIRED_COLUMNS = {"shipment_id", "attempted_at", "outcome", "hub"}
RETRYABLE_OUTCOMES = {
    "CUSTOMER_UNREACHABLE": "the customer was unreachable",
    "ADDRESS_ISSUE": "the address needs correction",
}


@dataclass(frozen=True)
class Attempt:
    shipment_id: str
    attempted_at: datetime
    outcome: str
    hub: str


@dataclass(frozen=True)
class Decision:
    latest: Attempt
    attempt_count: int
    action: str
    reason: str


def normalize_outcome(value: str) -> str:
    """Treat spaces, hyphens and underscores as equivalent separators."""
    return re.sub(r"[\s_-]+", "_", value.strip().upper()).strip("_")


def load_attempts(path: Path = DEFAULT_CSV) -> list[Attempt]:
    """Parse attempts in file order, counting identical CSV rows only once."""
    attempts = []
    seen_rows = set()

    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        columns = rows.fieldnames or []
        if len(columns) != len(set(columns)):
            raise ValueError("CSV header has duplicate column names.")
        missing_columns = REQUIRED_COLUMNS.difference(columns)
        if missing_columns:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing_columns))}")

        for row in rows:
            line = rows.line_num
            if None in row or None in row.values():
                raise ValueError(f"CSV line {line} has an unexpected number of fields.")

            row_values = tuple(row.values())
            if row_values in seen_rows:
                continue
            seen_rows.add(row_values)

            shipment_id = row["shipment_id"].strip()
            if not shipment_id:
                raise ValueError(f"CSV line {line} is missing a shipment ID.")
            try:
                attempted_at = datetime.strptime(row["attempted_at"].strip(), ATTEMPT_TIME_FORMAT)
            except ValueError as exc:
                raise ValueError(
                    f"CSV line {line} has an invalid attempt timestamp for {shipment_id}."
                ) from exc

            attempts.append(
                Attempt(
                    shipment_id=shipment_id,
                    attempted_at=attempted_at,
                    outcome=normalize_outcome(row["outcome"]) or "UNKNOWN",
                    hub=row["hub"].strip() or "Unknown",
                )
            )

    return attempts


def decide_shipments(attempts: Iterable[Attempt]) -> list[Decision]:
    """Return one decision per unresolved shipment, sorted by shipment ID."""
    histories = defaultdict(list)
    for attempt in attempts:
        histories[attempt.shipment_id].append(attempt)

    decisions = []
    for shipment_id in sorted(histories):
        history = histories[shipment_id]
        # A stable sort makes the later CSV row win when timestamps tie.
        history.sort(key=lambda attempt: attempt.attempted_at)
        if any(attempt.outcome == "DELIVERED" for attempt in history):
            continue
        decisions.append(_decide(history[-1], len(history)))

    return decisions


def _decide(latest: Attempt, count: int) -> Decision:
    outcome = latest.outcome
    context = f"{latest.shipment_id} at {latest.hub} on attempt {count}"
    if outcome == "DAMAGED":
        return Decision(latest, count, ESCALATE, f"{context}: the parcel was reported damaged.")
    if outcome == "REFUSED":
        return Decision(latest, count, RETURN, f"{context}: the customer refused the parcel.")
    if outcome not in RETRYABLE_OUTCOMES:
        return Decision(latest, count, ESCALATE, f"{context}: unrecognized outcome {outcome}.")

    failure = RETRYABLE_OUTCOMES[outcome]
    remaining = MAX_ATTEMPTS - count
    if remaining <= 0:
        return Decision(
            latest, count, RETURN,
            f"{context}: {failure} and the three-retry limit has been reached.",
        )

    retries = "retry remains" if remaining == 1 else "retries remain"
    return Decision(latest, count, RETRY, f"{context}: {failure}. {remaining} {retries}.")
