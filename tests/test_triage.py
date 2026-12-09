import tempfile
import unittest
from collections import Counter
from datetime import datetime
from pathlib import Path

from triage import ATTEMPT_TIME_FORMAT, DEFAULT_CSV, ESCALATE, RETRY, RETURN
from triage import Attempt, decide_shipments, load_attempts, normalize_outcome


def attempt(shipment_id, day, outcome, hub="BLR-KORA"):
    return Attempt(shipment_id, datetime(2026, 12, day, 10), outcome, hub)


class TriageTests(unittest.TestCase):
    def test_delivery_is_terminal(self):
        attempts = [
            attempt("S1", 3, "CUSTOMER_UNREACHABLE"),
            attempt("S1", 2, "DELIVERED"),
            attempt("S1", 1, "ADDRESS_ISSUE"),
        ]
        self.assertEqual(decide_shipments(attempts), [])

    def test_damage_and_refusal_take_precedence_over_retry_limit(self):
        for outcome, action, reason in [
            ("DAMAGED", ESCALATE, "damaged"),
            ("REFUSED", RETURN, "refused"),
        ]:
            with self.subTest(outcome=outcome):
                history = [attempt("S1", day, "ADDRESS_ISSUE") for day in range(1, 4)]
                history.append(attempt("S1", 4, outcome))
                decision, = decide_shipments(history)
                self.assertEqual(decision.action, action)
                self.assertIn(reason, decision.reason)

    def test_retryable_outcomes_at_attempt_limit(self):
        for outcome in ("CUSTOMER_UNREACHABLE", "ADDRESS_ISSUE"):
            history = [attempt("S1", day, outcome) for day in range(1, 6)]
            for count in range(1, 6):
                with self.subTest(outcome=outcome, count=count):
                    decision, = decide_shipments(history[:count])
                    self.assertEqual(decision.attempt_count, count)
                    self.assertEqual(decision.action, RETRY if count < 4 else RETURN)
                    if count == 3:
                        self.assertIn("1 retry remains", decision.reason)
                    elif count >= 4:
                        self.assertIn("three-retry limit", decision.reason)

    def test_latest_timestamp_and_hub_per_shipment(self):
        attempts = [
            attempt("S2", 2, "REFUSED"),
            attempt("S1", 3, "ADDRESS_ISSUE", "PNQ-HADP"),
            attempt("S1", 1, "REFUSED", "BLR-WHFD"),
            attempt("S1", 2, "CUSTOMER_UNREACHABLE"),
        ]
        first, second = decide_shipments(attempts)
        self.assertEqual(first.latest, attempts[1])
        self.assertEqual(first.attempt_count, 3)
        self.assertEqual(first.action, RETRY)
        self.assertEqual(second.latest.shipment_id, "S2")

    def test_same_timestamp_uses_later_csv_row(self):
        first = attempt("S1", 1, "ADDRESS_ISSUE")
        second = attempt("S1", 1, "DAMAGED", "BLR-WHFD")
        decision, = decide_shipments([first, second])
        self.assertEqual(decision.latest, second)
        self.assertEqual(decision.attempt_count, 2)
        self.assertEqual(decision.action, ESCALATE)

    def test_unknown_outcome_goes_to_support_even_at_retry_limit(self):
        history = [attempt("S1", day, "ADDRESS_ISSUE") for day in range(1, 4)]
        history.append(attempt("S1", 4, "LOST_IN_TRANSIT"))
        decision, = decide_shipments(history)
        self.assertEqual(decision.action, ESCALATE)
        self.assertIn("LOST_IN_TRANSIT", decision.reason)


class DatasetTests(unittest.TestCase):
    def load_csv(self, contents):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "attempts.csv"
            path.write_text(contents, encoding="utf-8")
            return load_attempts(path)

    def test_outcome_normalization(self):
        for spelling in (" CUSTOMER_unreachable ", "customer  unreachable", "Customer-Unreachable"):
            with self.subTest(spelling=spelling):
                self.assertEqual(normalize_outcome(spelling), "CUSTOMER_UNREACHABLE")

    def test_duplicate_row_and_blank_fields(self):
        attempts = self.load_csv(
            "shipment_id,attempted_at,outcome,hub\n"
            "S1,2026-12-01 10:00, address-issue ,BLR-KORA\n"
            "S1,2026-12-01 10:00, address-issue ,BLR-KORA\n"
            "S1,2026-12-02 10:00,,  \n"
        )
        decision, = decide_shipments(attempts)
        self.assertEqual(attempts[0].outcome, "ADDRESS_ISSUE")
        self.assertEqual(decision.attempt_count, 2)
        self.assertEqual(decision.latest.hub, "Unknown")
        self.assertEqual(decision.latest.outcome, "UNKNOWN")
        self.assertEqual(decision.action, ESCALATE)

    def test_duplicate_headers_are_rejected_before_outcomes_can_be_overwritten(self):
        with self.assertRaisesRegex(ValueError, "duplicate column names"):
            self.load_csv(
                "shipment_id,attempted_at,outcome,hub,outcome\n"
                "S1,2026-12-01 10:00,DAMAGED,BLR-KORA,DELIVERED\n"
            )

    def test_invalid_timestamp_reports_csv_line_and_shipment(self):
        with self.assertRaisesRegex(ValueError, "line 2.*S1"):
            self.load_csv(
                "shipment_id,attempted_at,outcome,hub\n"
                "S1,yesterday,ADDRESS_ISSUE,BLR-KORA\n"
            )

    def test_supplied_dataset(self):
        attempts = load_attempts(DEFAULT_CSV)
        decisions = decide_shipments(attempts)
        by_id = {decision.latest.shipment_id: decision for decision in decisions}
        delivered = {row.shipment_id for row in attempts if row.outcome == "DELIVERED"}

        self.assertEqual(len(attempts), 59)
        self.assertEqual(len({row.shipment_id for row in attempts}), 36)
        self.assertEqual(len(decisions), len(by_id))
        self.assertEqual(set(by_id), {row.shipment_id for row in attempts} - delivered)
        self.assertEqual(Counter(row.action for row in decisions), {RETRY: 13, ESCALATE: 9, RETURN: 3})
        self.assertTrue(all(row.latest.shipment_id in row.reason for row in decisions))
        self.assertEqual(by_id["SF1001"].attempt_count, 1)
        self.assertEqual(by_id["SF1007"].latest.hub, "BLR-WHFD")
        self.assertEqual(by_id["SF1007"].latest.attempted_at.strftime(ATTEMPT_TIME_FORMAT),
                         "2026-12-03 10:20")
        self.assertEqual(by_id["SF2001"].attempt_count, 4)
        self.assertEqual(by_id["SF2001"].action, RETURN)
        self.assertNotIn("SF2002", by_id)
        self.assertEqual(by_id["SF2004"].action, RETRY)
        self.assertEqual(by_id["SF2005"].latest.hub, "Unknown")
        self.assertEqual(by_id["SF2006"].action, ESCALATE)
