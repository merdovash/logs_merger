from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set

from .backend import build_backend_report
from .constants import START, QUEUE, FINISH, RETURN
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
    backend_offset_ms: float = 0.0,
    react_offset_ms: float = 0.0,
) -> ExecutionReport:
    """
    Parse HAR + backend CSV + React JSON and merge them into a single ExecutionReport.

    Args:
        har_file: Path to the HAR file.
        backend_file: Path to the backend CSV file.
        react_file: Optional path to the React JSON file.
        idle_gap_ms: Max idle gap.
        max_duration_ms: Max duration limit.
        backend_offset_ms: Time offset for backend events.
        react_offset_ms: Time offset for React events.
    """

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
        offset_ms=backend_offset_ms,
    )

    reports = [har_report, backend_report]

    if react_file:
        # Use HAR page's startedDateTime as base time for React events (navigation start)
        base_time = None
        if har_report.pages:
            first_page = next(iter(har_report.pages.values()), None)
            if first_page and first_page.get("startedDateTime"):
                from .parser import _parse_datetime
                base_time = _parse_datetime(first_page["startedDateTime"])
        
        # Fallback to first event time if no page info available
        if not base_time:
            base_time = har_report.events[0].started_at if har_report.events else datetime.now(timezone.utc)
            
        react_report = build_react_report(
            react_file,
            base_time=base_time,
            idle_gap_ms=idle_gap_ms,
            max_duration_ms=max_duration_ms,
            offset_ms=react_offset_ms,
        )
        
        reports.append(react_report)

    combined_report = merge_reports(reports)
    
    if react_file:
        # Re-sort and re-sequence after merging
        combined_report.events.sort(key=lambda e: e.started_at)
        combined_report.events = _resequence(combined_report.events)
        
    return combined_report


def render_combined_report(
    har_file: Path | str,
    backend_file: Path | str,
    react_file: Optional[Path | str] = None,
    *,
    output_format: str = "table",
    limit: Optional[int] = None,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
    backend_offset_ms: float = 0.0,
    react_offset_ms: float = 0.0,
) -> str:
    """
    Build and render a combined report.

    Args:
        har_file: Path to the HAR file.
        backend_file: Path to the backend CSV file.
        react_file: Optional path to the React JSON file.
        output_format: Output format (table, markdown, json).
        limit: Max number of events to show.
        idle_gap_ms: Max idle gap.
        max_duration_ms: Max duration limit.
        backend_offset_ms: Time offset for backend events.
        react_offset_ms: Time offset for React events.
    """
    report = build_combined_report(
        har_file,
        backend_file,
        react_file=react_file,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
        backend_offset_ms=backend_offset_ms,
        react_offset_ms=react_offset_ms,
    )
    return format_report(report, output_format, limit)


def merge_reports(reports: Iterable[ExecutionReport]) -> ExecutionReport:
    """Merge multiple execution reports into one, synchronizing events."""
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

    # Combine all events without forced synchronization
    events = ui_events + backend_events + react_events
    events.sort(key=lambda event: event.started_at)
    events = _resequence(events)

    # Calculate UI delay for backend queue events
    ui_starts: Dict[str, datetime] = {}
    for event in events:
        if event.source == "ui" and event.status_text == START:
            if event.body_method:
                ui_starts[event.body_method] = event.started_at
        
        if event.source == "backend" and event.status_text == QUEUE:
            # Try exact match
            ui_start = ui_starts.get(event.body_method)
            
            # If not found, try matching suffix (e.g. "Method" matches "Service.Method")
            if not ui_start and event.body_method:
                for ui_method, timestamp in ui_starts.items():
                    if event.body_method.endswith(f".{ui_method}") or ui_method.endswith(f".{event.body_method}"):
                        ui_start = timestamp
                        break

            if ui_start:
                delta = (event.started_at - ui_start).total_seconds() * 1000.0
                event.metadata["ui_delay_ms"] = delta
    # Calculate totals
    total_worker_time = 0.0
    total_overhead = 0.0
    total_rerender_time = 0.0
    
    # For response time calculation
    backend_finishes: Dict[str, datetime] = {}
    backend_returns: Dict[str, datetime] = {}
    
    # Track start times for duration calculation
    backend_starts: Dict[str, datetime] = {}
    react_starts: Dict[str, datetime] = {}

    # Find first UI finish event
    first_ui_finish: Optional[datetime] = None
    for event in events:
        if event.source == "ui" and event.status_text == "finish":
            first_ui_finish = event.started_at
            break

    for event in events:
        # Rerender time: calculated between [react][start] and [react][finish]
        if event.source == "react":
            phase = event.metadata.get("phase")
            commit_id = event.metadata.get("commit_id")
            
            if phase == "start" and commit_id:
                react_starts[commit_id] = event.started_at
            elif phase == "finish" and commit_id:
                start_time = react_starts.pop(commit_id, None)
                if start_time:
                    # Only count rerenders that start AFTER the first UI finish
                    if first_ui_finish and start_time > first_ui_finish:
                        total_rerender_time += (event.started_at - start_time).total_seconds() * 1000.0

        # Worker time: calculated between [bl][start] and [bl][finish]
        if event.source == "backend":
            phase = event.metadata.get("phase")
            req_uuid = event.metadata.get("request_uuid")
            
            if phase == START:
                if req_uuid:
                    backend_starts[req_uuid] = event.started_at
            elif phase == FINISH:
                if req_uuid:
                    start_time = backend_starts.pop(req_uuid, None)
                    if start_time:
                        total_worker_time += (event.started_at - start_time).total_seconds() * 1000.0
                
                if event.body_method:
                    # For finish event, started_at is the finish time
                    backend_finishes[event.body_method] = event.started_at
            elif phase == RETURN:
                # Track return events (from queue operations)
                if event.body_method:
                    backend_returns[event.body_method] = event.started_at

        # Overhead - Network (ui_delay_ms)
        if event.metadata.get("ui_delay_ms"):
            total_overhead += event.metadata["ui_delay_ms"]
            
        # Overhead - Queue (queue_wait_ms)
        if event.metadata.get("queue_wait_ms"):
            total_overhead += event.metadata["queue_wait_ms"]

    # Overhead - Response (UI finish - Backend finish/return)
    for event in events:
        if event.source == "ui" and event.status_text == "finish":
            # Try to find backend return (queue operations) or finish (worker operations)
            backend_completion = None
            
            # First try return (for queue operations)
            backend_completion = backend_returns.get(event.body_method)
            
            # If not found, try matching suffix for return
            if not backend_completion and event.body_method:
                for backend_method, timestamp in backend_returns.items():
                    if event.body_method.endswith(f".{backend_method}") or backend_method.endswith(f".{event.body_method}"):
                        backend_completion = timestamp
                        break
            
            # If still not found, try finish (for worker operations)
            if not backend_completion:
                backend_completion = backend_finishes.get(event.body_method)
                
                # If not found, try matching suffix for finish
                if not backend_completion and event.body_method:
                    for backend_method, timestamp in backend_finishes.items():
                        if event.body_method.endswith(f".{backend_method}") or backend_method.endswith(f".{event.body_method}"):
                            backend_completion = timestamp
                            break
            
            if backend_completion:
                response_time = (event.started_at - backend_completion).total_seconds() * 1000.0
                if response_time > 0:
                    total_overhead += response_time

    duration_ms = _compute_total_duration(events)
    generated_at = datetime.now(timezone.utc)

    return ExecutionReport(
        source=Path("combined"),
        generated_at=generated_at,
        duration_ms=duration_ms,
        total_worker_time_ms=total_worker_time,
        total_overhead_ms=total_overhead,
        total_rerender_time_ms=total_rerender_time,
        pages=pages,
        events=events,
    )


def _resequence(events: List[TimelineEvent]) -> List[TimelineEvent]:
    """Re-assign sequence numbers and recalculate offsets."""
    if not events:
        return events
    first = events[0].started_at
    for idx, event in enumerate(events, start=1):
        event.sequence = idx
        event.since_start_ms = (event.started_at - first).total_seconds() * 1000.0
    return events


def _compute_total_duration(events: List[TimelineEvent]) -> float:
    """Compute the total duration of the event sequence."""
    if not events:
        return 0.0
    start = events[0].started_at
    end = max(event.started_at + timedelta(milliseconds=event.duration_ms) for event in events)
    return max((end - start).total_seconds() * 1000.0, 0.0)


def _collect_front_methods(events: List[TimelineEvent]) -> Set[str]:
    """Collect all method names from UI events."""
    methods: Set[str] = set()
    for event in events:
        if event.body_method:
            methods.add(event.body_method)
    return methods




