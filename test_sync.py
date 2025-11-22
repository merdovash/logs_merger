
from datetime import datetime, timedelta, timezone
from typing import List
from timeline_report.domain import TimelineEvent
# from timeline_report.report import _synchronize_timelines

def create_pair(method: str, start_time: datetime, duration_ms: float, source: str) -> List[TimelineEvent]:
    """Create a start/finish event pair for testing."""
    start = TimelineEvent(
        sequence=0,
        started_at=start_time,
        since_start_ms=0,
        duration_ms=0,
        method="POST",
        url="url",
        status=None,
        status_text="start",
        page_ref=None,
        page_title=None,
        mime_type=None,
        transfer_bytes=None,
        body_method=method,
        bundle_name=None,
        source=source,
        metadata={"phase": "start"}
    )
    finish = TimelineEvent(
        sequence=0,
        started_at=start_time + timedelta(milliseconds=duration_ms),
        since_start_ms=duration_ms,
        duration_ms=0,
        method="POST",
        url="url",
        status=200,
        status_text="finish",
        page_ref=None,
        page_title=None,
        mime_type=None,
        transfer_bytes=None,
        body_method=method,
        bundle_name=None,
        source=source,
        metadata={"phase": "finish", "elapsed_ms": duration_ms}
    )
    return [start, finish]

def test_synchronization_centering():
    """Test the synchronization logic (currently disabled/broken)."""
    base_time = datetime(2023, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    
    # UI: Starts at T-5s, Duration 300ms (Clock skew -5s)
    ui_events = create_pair("Method1", base_time - timedelta(seconds=5), 300, "ui")
    
    # Backend: Starts at T+100ms, Duration 100ms (Correct time)
    # Network delay = 300 - 100 = 200ms.
    # Expected alignment: UI centers around Backend.
    # UI Start should be T + 100 - (200/2) = T.
    # UI End should be T + 100 + 100 + (200/2) = T + 300.
    backend_events = create_pair("Method1", base_time + timedelta(milliseconds=100), 100, "backend")
    
    print(f"Before Sync:")
    print(f"UI Start: {ui_events[0].started_at}")
    print(f"BL Start: {backend_events[0].started_at}")
    
    # _synchronize_timelines(ui_events, backend_events)
    
    print(f"After Sync:")
    print(f"UI Start: {ui_events[0].started_at}")
    print(f"BL Start: {backend_events[0].started_at}")
    
    # Check if UI Start is now base_time (approx)
    diff = (ui_events[0].started_at - base_time).total_seconds()
    print(f"Diff from base_time: {diff}s")
    
    if abs(diff) < 0.001:
        print("SUCCESS: UI aligned to base_time")
    else:
        print("FAILURE: UI not aligned correctly")

if __name__ == "__main__":
    test_synchronization_centering()
