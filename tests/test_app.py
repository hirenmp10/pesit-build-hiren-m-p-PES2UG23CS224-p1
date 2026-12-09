import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from triage import Attempt

APP = Path(__file__).resolve().parents[1] / "app.py"


class AppTests(unittest.TestCase):
    def test_all_hubs_and_hub_filters_with_supplied_csv(self):
        app = AppTest.from_file(str(APP)).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "Failed Delivery Triage")
        self.assertEqual(app.selectbox[0].options,
                         ["All Hubs", "BLR-KORA", "BLR-WHFD", "PNQ-HADP", "Unknown"])
        table = app.dataframe[0].value
        self.assertEqual(len(table), 25)
        self.assertEqual(list(table.columns),
                         ["Shipment ID", "Hub", "Latest attempt", "Latest outcome",
                          "Attempt count", "Next action", "Reason"])

        for hub in app.selectbox[0].options[1:]:
            with self.subTest(hub=hub):
                app.selectbox[0].select(hub).run()
                self.assertFalse(app.exception)
                filtered = app.dataframe[0].value
                self.assertEqual(set(filtered["Shipment ID"]),
                                 set(table.loc[table["Hub"] == hub, "Shipment ID"]))

        app.selectbox[0].select(None).run()
        self.assertEqual(len(app.dataframe[0].value), 25)

    def test_empty_result_for_hub_with_only_delivered_shipments(self):
        timestamp = datetime(2026, 12, 1)
        attempts = [
            Attempt("S1", timestamp, "ADDRESS_ISSUE", "East"),
            Attempt("S2", timestamp, "DELIVERED", "West"),
        ]
        with patch("triage.load_attempts", return_value=attempts):
            app = AppTest.from_file(str(APP)).run()
            app.selectbox[0].select("West").run()

        self.assertFalse(app.exception)
        self.assertFalse(app.dataframe)
        self.assertEqual(app.info[0].value, "No unresolved shipments for this selection.")

    def test_all_hubs_option_is_distinct_from_literal_hub_name(self):
        timestamp = datetime(2026, 12, 1)
        attempts = [
            Attempt("S1", timestamp, "DAMAGED", "All Hubs"),
            Attempt("S2", timestamp, "REFUSED", "West"),
        ]
        with patch("triage.load_attempts", return_value=attempts):
            app = AppTest.from_file(str(APP)).run()
            self.assertEqual(app.selectbox[0].options, ["All Hubs", "All Hubs (hub)", "West"])
            self.assertEqual(len(app.dataframe[0].value), 2)
            app.selectbox[0].select("All Hubs").run()

        self.assertFalse(app.exception)
        self.assertEqual(list(app.dataframe[0].value["Shipment ID"]), ["S1"])
