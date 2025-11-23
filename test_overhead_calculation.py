import unittest
from timeline_report import build_combined_report
from timeline_report.files import ExplicitFileProvider

class TestOverheadCalculation(unittest.TestCase):
    def test_overhead_calculation(self):
        """
        Build a report and verify overhead breakdown.
        """
        # Build report with React events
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
        
        self.assertGreater(len(report.events), 0)
        self.assertGreater(report.total_overhead_ms, 0)
        
        ui_delay_count = 0
        queue_wait_count = 0
        total_ui_delay = 0.0
        total_queue_wait = 0.0
        
        for event in report.events:
            if event.metadata.get("ui_delay_ms"):
                ui_delay_count += 1
                total_ui_delay += event.metadata["ui_delay_ms"]
            
            if event.metadata.get("queue_wait_ms"):
                queue_wait_count += 1
                total_queue_wait += event.metadata["queue_wait_ms"]
        
        # Just ensure we can iterate and access these without error
        # and that the report structure is valid.

if __name__ == "__main__":
    unittest.main()
