"""Test script for offset auto-calculation."""
import unittest
from pathlib import Path
from timeline_report.files import FolderFileProvider
from timeline_report.report import build_combined_report, format_report

class TestOffsetAuto(unittest.TestCase):
    def test_offset_auto_calculation(self):
        """Test script for offset auto-calculation."""
        # Test with folder "3" (which contains HAR, backend CSV, and React JSON)
        folder = Path("3")
        
        if not folder.exists():
            self.skipTest(f"Folder '{folder}' not found. Please provide a valid folder path.")
            
        provider = FolderFileProvider(folder)
        
        report = build_combined_report(provider)
        
        self.assertGreater(len(report.events), 0, "Report should contain events")
        self.assertGreater(report.duration_ms, 0, "Report duration should be positive")
        
        # Optional: Print stats if needed for debugging, but tests should generally be quiet
        # print(f"\nReport statistics:")
        # print(f"  Total events: {len(report.events)}")
        # print(f"  Duration: {report.duration_ms:.2f} ms")
        # print(f"  Worker time: {report.total_worker_time_ms:.2f} ms")
        # print(f"  Overhead: {report.total_overhead_ms:.2f} ms")
        # print(f"  Rerender time: {report.total_rerender_time_ms:.2f} ms")

if __name__ == "__main__":
    unittest.main()
