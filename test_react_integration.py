import unittest
from pathlib import Path
from timeline_report.report import render_combined_report, build_combined_report
from timeline_report.files import ExplicitFileProvider

class TestReactIntegration(unittest.TestCase):
    def test_react_integration(self):
        """Test the integration of React events into the combined report."""
        base_dir = Path("d:/har/parser/src/3")
        har_file = base_dir / "ui.har"
        backend_file = base_dir / "backend.csv"
        react_file = base_dir / "react.json"
        
        if not base_dir.exists():
             self.skipTest(f"Directory {base_dir} not found")
        
        provider = ExplicitFileProvider(
            har=har_file,
            backend=backend_file,
            react=react_file
        )
        
        # Test rendering
        report_output = render_combined_report(
            provider,
            output_format="table",
            limit=200
        )
        self.assertIsInstance(report_output, str)
        self.assertGreater(len(report_output), 0)
        
        # Test building and counting
        raw_report = build_combined_report(provider)
        counts = {}
        for event in raw_report.events:
            counts[event.source] = counts.get(event.source, 0) + 1
            
        self.assertIn("react", counts)
        self.assertGreater(counts["react"], 0)

if __name__ == "__main__":
    unittest.main()
