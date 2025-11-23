"""
Test script to show which event pairs are being created in the waterfall chart.
"""
import unittest
from timeline_report import build_combined_report
from timeline_report.waterfall import WaterfallChart
from timeline_report.files import ExplicitFileProvider

class TestPairs(unittest.TestCase):
    def test_event_pairs(self):
        """
        Test that event pairs are correctly created in the waterfall chart.
        """
        try:
            provider = ExplicitFileProvider(
                har="./3/ui.har",
                backend="./3/backend.csv",
                react="./3/react.json"
            )
            report = build_combined_report(provider)
        except FileNotFoundError:
            self.skipTest("Test files not found in ./3/")
            return

        # Create chart instance to access the pairing logic
        chart = WaterfallChart(report, title="Event Pairs Test")
        pairs = chart._group_into_pairs(report.events)
        
        self.assertGreater(len(pairs), 0)
        
        # Verify pair structure
        for pair in pairs:
            self.assertIn("type", pair)
            self.assertIn("start", pair)
            self.assertIn("end", pair)
            self.assertGreaterEqual(pair["end"].since_start_ms, pair["start"].since_start_ms)

if __name__ == "__main__":
    unittest.main()
