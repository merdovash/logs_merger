from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, List, Optional, Set

from .backend import build_backend_report
from .domain import ExecutionReport, MAX_IDLE_GAP_MS, TimelineEvent
from .formatter import format_report
from .parser import build_execution_report
from .react import build_react_report


def build_combined_report(
    har_file: Path | str,
    backend_file: Path | str,
    react_file: Optional[Path | str] = None,
    *,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
) -> ExecutionReport:
    """Parse HAR + backend CSV + React JSON and merge them into a single ExecutionReport."""

    har_report = build_execution_report(
        har_file,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
    )
    allowed_methods = _collect_front_methods(har_report.events)

    backend_report = build_backend_report(
        backend_file,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
        allowed_methods=allowed_methods or None,
    )

    reports = [har_report, backend_report]

    if react_file:
        # Use the start time of the first HAR event as the base time for React events
        base_time = har_report.events[0].started_at if har_report.events else datetime.now(timezone.utc)
        react_report = build_react_report(
            react_file,
            base_time=base_time,
            idle_gap_ms=idle_gap_ms,
            max_duration_ms=max_duration_ms,
        )
        reports.append(react_report)

    return merge_reports(reports)


def render_combined_report(
    har_file: Path | str,
    backend_file: Path | str,
    react_file: Optional[Path | str] = None,
    *,
    output_format: str = "table",
    limit: Optional[int] = None,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
) -> str:
    report = build_combined_report(
        har_file,
        backend_file,
        react_file=react_file,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
    )
    return format_report(report, output_format, limit)


def merge_reports(reports: Iterable[ExecutionReport]) -> ExecutionReport:
    reports = [report for report in reports if report.events]
    events: List[TimelineEvent] = []
    pages = {}

    # Separate events by source
    ui_events = []
    backend_events = []
    react_events = []
    
    for report in reports:
        for event in report.events:
            if event.source == "backend":
                backend_events.append(event)
            elif event.source == "react":
                react_events.append(event)
            else:
                ui_events.append(event)
        pages.update(report.pages)

    # Synchronize UI events to backend time (guessing timezone offset)
    _synchronize_timelines(ui_events, backend_events, additional_events=react_events)
    
    # Combine all events
    events = ui_events + backend_events + react_events
    events.sort(key=lambda event: event.started_at)
    events = _resequence(events)
    duration_ms = _compute_total_duration(events)
    generated_at = datetime.now(timezone.utc)

    return ExecutionReport(
        source=Path("combined"),
        generated_at=generated_at,
        total_requests=len(events),
        duration_ms=duration_ms,
        pages=pages,
        events=events,
    )


def _synchronize_timelines(
    ui_events: List[TimelineEvent],
    backend_events: List[TimelineEvent],
    additional_events: Optional[List[TimelineEvent]] = None,
) -> None:
    """
    Align UI events to Backend events by centering the Backend execution within the UI request.
    This handles:
    1. Timezone offsets (e.g. 3 hours)
    2. Clock skew (e.g. 5 seconds)
    3. Network delay (spreads the overhead evenly before and after the backend execution)
    
    If additional_events is provided, they are also shifted by the calculated offset.
    """
    if not ui_events or not backend_events:
        return

    # Helper to group events by method and sequence index
    def group_by_method(events: List[TimelineEvent]) -> Dict[str, List[Dict[str, Optional[TimelineEvent]]]]:
        grouped = {}
        # First, collect all events for each method
        raw_groups = {}
        for event in events:
            if not event.body_method:
                continue
            if event.body_method not in raw_groups:
                raw_groups[event.body_method] = []
            raw_groups[event.body_method].append(event)
        
        # Now pair start/finish events
        for method, method_events in raw_groups.items():
            # Sort by time to ensure we pair correctly
            method_events.sort(key=lambda e: e.started_at)
            
            pairs = []
            current_pair = {"start": None, "finish": None}
            
            for event in method_events:
                phase = event.metadata.get("phase")
                if phase == "start":
                    if current_pair["start"]:
                        # Found a new start before previous finished, push incomplete pair
                        pairs.append(current_pair)
                        current_pair = {"start": None, "finish": None}
                    current_pair["start"] = event
                elif phase == "finish":
                    if current_pair["start"]:
                        current_pair["finish"] = event
                        pairs.append(current_pair)
                        current_pair = {"start": None, "finish": None}
                    else:
                        # Finish without start? Ignore or handle
                        pass
            
            if current_pair["start"]:
                pairs.append(current_pair)
                
            grouped[method] = pairs
        return grouped

    ui_groups = group_by_method(ui_events)
    backend_groups = group_by_method(backend_events)
    
    offsets = []
    
    for method, ui_pairs in ui_groups.items():
        backend_pairs = backend_groups.get(method)
        if not backend_pairs:
            continue
            
        # Match pairs chronologically
        # We assume the N-th UI call corresponds to the N-th Backend call
        count = min(len(ui_pairs), len(backend_pairs))
        for i in range(count):
            ui_p = ui_pairs[i]
            bl_p = backend_pairs[i]
            
            if not (ui_p["start"] and ui_p["finish"] and bl_p["start"] and bl_p["finish"]):
                continue
                
            # Calculate midpoints
            # UI Midpoint
            ui_start = ui_p["start"].started_at
            ui_end = ui_p["finish"].started_at
            ui_mid = ui_start + (ui_end - ui_start) / 2
            
            # Backend Midpoint
            bl_start = bl_p["start"].started_at
            bl_end = bl_p["finish"].started_at
            bl_mid = bl_start + (bl_end - bl_start) / 2
            
            # Calculate offset required to move UI Midpoint to Backend Midpoint
            # Target UI Mid = BL Mid
            # Offset = Target - Current = BL Mid - UI Mid
            diff = (bl_mid - ui_mid).total_seconds()
            offsets.append(diff)

    if not offsets:
        return

    # Calculate median offset
    offsets.sort()
    median_offset = offsets[len(offsets) // 2]
    
    # Apply offset to ALL UI events
    adjustment = timedelta(seconds=median_offset)
    for event in ui_events:
        event.started_at += adjustment
        
    # Apply offset to additional events (e.g. React)
    if additional_events:
        for event in additional_events:
            event.started_at += adjustment


def _resequence(events: List[TimelineEvent]) -> List[TimelineEvent]:
    if not events:
        return events
    first = events[0].started_at
    for idx, event in enumerate(events, start=1):
        event.sequence = idx
        event.since_start_ms = (event.started_at - first).total_seconds() * 1000.0
    return events


def _compute_total_duration(events: List[TimelineEvent]) -> float:
    if not events:
        return 0.0
    start = events[0].started_at
    end = max(event.started_at + timedelta(milliseconds=event.duration_ms) for event in events)
    return max((end - start).total_seconds() * 1000.0, 0.0)


def _collect_front_methods(events: List[TimelineEvent]) -> Set[str]:
    methods: Set[str] = set()
    for event in events:
        if event.body_method:
            methods.add(event.body_method)
    return methods

