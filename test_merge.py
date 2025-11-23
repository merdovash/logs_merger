import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from timeline_report.domain import TimelineEvent, ExecutionReport
from timeline_report.report import merge_reports
from timeline_report.offset import calculate_and_apply_offsets
from timeline_report.constants import START, FINISH

class TestMerge(unittest.TestCase):
    def test_method_based_alignment(self):
        """Test that backend events are correctly aligned with UI events based on method name."""
        base_time = datetime(2023, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        
        # UI Report: Method "TestMethod" starts at base_time, finishes at base_time + 200ms
        ui_start = TimelineEvent(
            sequence=1,
            started_at=base_time,
            since_start_ms=0,
            duration_ms=0,
            method="POST",
            url="http://ui.com",
            status=None,
            status_text=START,
            page_ref=None,
            page_title=None,
            mime_type=None,
            transfer_bytes=None,
            body_method="TestMethod",
            bundle_name=None,
            source="ui",
            metadata={"phase": START, "request_uuid": "req1"}
        )
        
        ui_finish = TimelineEvent(
            sequence=2,
            started_at=base_time + timedelta(milliseconds=200),
            since_start_ms=200,
            duration_ms=0,
            method="POST",
            url="http://ui.com",
            status=200,
            status_text=FINISH,
            page_ref=None,
            page_title=None,
            mime_type=None,
            transfer_bytes=None,
            body_method="TestMethod",
            bundle_name=None,
            source="ui",
            metadata={"phase": FINISH, "elapsed_ms": 200, "request_uuid": "req1"}
        )
        
        ui_report = ExecutionReport(
            source=Path("ui.har"),
            generated_at=datetime.now(),
            duration_ms=200,
            pages={},
            events=[ui_start, ui_finish]
        )
        
        # Backend Report: Method "TestMethod" has its own timeline
        # Backend start at 0ms (relative), finish at 100ms (relative)
        backend_start = TimelineEvent(
            sequence=1,
            started_at=datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc),  # Different absolute time
            since_start_ms=0,
            duration_ms=0,
            method="POST",
            url="backend://host",
            status=None,
            status_text=START,
            page_ref=None,
            page_title=None,
            mime_type=None,
            transfer_bytes=None,
            body_method="TestMethod",
            bundle_name=None,
            source="backend",
            metadata={"phase": START, "request_uuid": "req1"}
        )
        
        backend_finish = TimelineEvent(
            sequence=2,
            started_at=datetime(2023, 1, 1, 10, 0, 0, 100000, tzinfo=timezone.utc),  # Different absolute time
            since_start_ms=100,
            duration_ms=0,
            method="POST",
            url="backend://host",
            status=200,
            status_text=FINISH,
            page_ref=None,
            page_title=None,
            mime_type=None,
            transfer_bytes=None,
            body_method="TestMethod",
            bundle_name=None,
            source="backend",
            metadata={"phase": FINISH, "elapsed_ms": 100, "request_uuid": "req1"}
        )
        
        backend_report = ExecutionReport(
            source=Path("backend.csv"),
            generated_at=datetime.now(),
            duration_ms=100,
            pages={},
            events=[backend_start, backend_finish]
        )
        
        merged = merge_reports([ui_report, backend_report])
        calculate_and_apply_offsets(merged.events)
        
        ui_start_event = next(e for e in merged.events if e.source == "ui" and e.metadata.get("phase") == START)
        backend_start_event = next(e for e in merged.events if e.source == "backend" and e.metadata.get("phase") == START)
        backend_finish_event = next(e for e in merged.events if e.source == "backend" and e.metadata.get("phase") == FINISH)
        ui_finish_event = next(e for e in merged.events if e.source == "ui" and e.metadata.get("phase") == FINISH)
        
        # Backend should start at or after UI start
        self.assertGreaterEqual(backend_start_event.started_at, ui_start_event.started_at)
        
        # Backend should finish before UI finish
        self.assertLessEqual(backend_finish_event.started_at, ui_finish_event.started_at)

if __name__ == "__main__":
    unittest.main()
