
from datetime import datetime, timedelta, timezone
from pathlib import Path
from timeline_report.domain import TimelineEvent, ExecutionReport
from timeline_report.report import merge_reports

def test_method_based_alignment():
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
        status_text="start",
        page_ref=None,
        page_title=None,
        mime_type=None,
        transfer_bytes=None,
        body_method="TestMethod",
        bundle_name=None,
        source="ui",
        metadata={"phase": "start"}
    )
    
    ui_finish = TimelineEvent(
        sequence=2,
        started_at=base_time + timedelta(milliseconds=200),
        since_start_ms=200,
        duration_ms=0,
        method="POST",
        url="http://ui.com",
        status=200,
        status_text="finish",
        page_ref=None,
        page_title=None,
        mime_type=None,
        transfer_bytes=None,
        body_method="TestMethod",
        bundle_name=None,
        source="ui",
        metadata={"phase": "finish", "elapsed_ms": 200}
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
        status_text="start",
        page_ref=None,
        page_title=None,
        mime_type=None,
        transfer_bytes=None,
        body_method="TestMethod",
        bundle_name=None,
        source="backend",
        metadata={"phase": "start"}
    )
    
    backend_finish = TimelineEvent(
        sequence=2,
        started_at=datetime(2023, 1, 1, 10, 0, 0, 100000, tzinfo=timezone.utc),  # Different absolute time
        since_start_ms=100,
        duration_ms=0,
        method="POST",
        url="backend://host",
        status=200,
        status_text="finish",
        page_ref=None,
        page_title=None,
        mime_type=None,
        transfer_bytes=None,
        body_method="TestMethod",
        bundle_name=None,
        source="backend",
        metadata={"phase": "finish", "elapsed_ms": 100}
    )
    
    backend_report = ExecutionReport(
        source=Path("backend.csv"),
        generated_at=datetime.now(),
        duration_ms=100,
        pages={},
        events=[backend_start, backend_finish]
    )
    
    merged = merge_reports([ui_report, backend_report])
    
    print(f"Merged events count: {len(merged.events)}")
    for i, event in enumerate(merged.events):
        phase = event.metadata.get("phase", "?")
        print(f"Event {i}: [{event.source}][{phase}] {event.body_method} at {event.started_at}")
        
    # Verification
    # Expected order:
    # 1. UI start at base_time (0ms)
    # 2. Backend start at base_time + 0ms (aligned to UI start)
    # 3. Backend finish at base_time + 100ms
    # 4. UI finish at base_time + 200ms
    
    ui_start_event = next(e for e in merged.events if e.source == "ui" and e.metadata.get("phase") == "start")
    backend_start_event = next(e for e in merged.events if e.source == "backend" and e.metadata.get("phase") == "start")
    backend_finish_event = next(e for e in merged.events if e.source == "backend" and e.metadata.get("phase") == "finish")
    ui_finish_event = next(e for e in merged.events if e.source == "ui" and e.metadata.get("phase") == "finish")
    
    print(f"\nUI start: {ui_start_event.started_at}")
    print(f"Backend start: {backend_start_event.started_at}")
    print(f"Backend finish: {backend_finish_event.started_at}")
    print(f"UI finish: {ui_finish_event.started_at}")
    
    # Backend should start at or after UI start
    if backend_start_event.started_at >= ui_start_event.started_at:
        print("\nSUCCESS: Backend starts at or after UI start.")
    else:
        print("\nFAILURE: Backend starts before UI start.")
        
    # Backend should finish before UI finish
    if backend_finish_event.started_at <= ui_finish_event.started_at:
        print("SUCCESS: Backend finishes before UI finish.")
    else:
        print("FAILURE: Backend finishes after UI finish.")

if __name__ == "__main__":
    test_method_based_alignment()
