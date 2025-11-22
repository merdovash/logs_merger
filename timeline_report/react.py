
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .domain import ExecutionReport, MAX_IDLE_GAP_MS, TimelineEvent


class ReactParsingError(Exception):
    """Raised when React log parsing fails."""


class ReactTimelineBuilder:
    """Builds a chronological execution report based on React Profiler logs."""

    def __init__(
        self,
        json_path: Path,
        base_time: datetime,
        *,
        idle_gap_ms: float = MAX_IDLE_GAP_MS,
        max_duration_ms: Optional[float] = None,
    ):
        self.json_path = Path(json_path)
        self.base_time = base_time
        self.idle_gap_ms = idle_gap_ms
        self.max_duration_ms = max_duration_ms

    def build(self) -> ExecutionReport:
        data = self._load_json()
        events = self._build_events(data)
        
        duration_ms = self._compute_total_duration(events)
        if self.max_duration_ms is not None:
            duration_ms = min(duration_ms, self.max_duration_ms)

        return ExecutionReport(
            source=self.json_path,
            generated_at=datetime.now(timezone.utc),
            total_requests=len(events),
            duration_ms=duration_ms,
            pages={},
            events=events,
        )

    def _load_json(self) -> Dict[str, Any]:
        if not self.json_path.exists():
            raise ReactParsingError(f"React log file not found: {self.json_path}")

        try:
            with self.json_path.open("r", encoding="utf-8") as fp:
                return json.load(fp)
        except json.JSONDecodeError as exc:
            raise ReactParsingError(f"Invalid React JSON: {exc}") from exc

    def _build_events(self, data: Dict[str, Any]) -> List[TimelineEvent]:
        events: List[TimelineEvent] = []
        
        roots = data.get("dataForRoots", [])
        if not roots:
            return []

        for root in roots:
            component_map = self._build_component_map(root.get("snapshots", []))
            commits = root.get("commitData", [])
            
            for commit in commits:
                timestamp = commit.get("timestamp", 0)
                duration = commit.get("duration", 0)
                
                # React timestamp is usually relative to performance.now() (navigation start)
                started_at = self.base_time + timedelta(milliseconds=timestamp)
                
                # Identify top expensive components
                top_components = self._get_top_components(commit, component_map)
                
                metadata = {
                    "phase": "finish", # React commits are point-in-time (or duration ending at timestamp?)
                    # Usually timestamp is when the commit happened. Duration is how long it took.
                    # So start = timestamp - duration? Or start = timestamp?
                    # React Profiler "timestamp" is usually the commit time.
                    # Let's assume start = timestamp - duration.
                    "elapsed_ms": duration,
                    "top_components": top_components
                }
                
                # Adjust start time to be start of the commit
                commit_start = started_at - timedelta(milliseconds=duration)
                
                # Create a pair of events? Or just one?
                # The existing system likes pairs (start/finish).
                
                events.extend([
                    TimelineEvent(
                        sequence=0,
                        started_at=commit_start,
                        since_start_ms=0.0,
                        duration_ms=0.0,
                        method="COMMIT",
                        url="react://root",
                        status=None,
                        status_text="start",
                        page_ref=None,
                        page_title=None,
                        mime_type=None,
                        transfer_bytes=None,
                        body_method="React Commit",
                        bundle_name=None,
                        source="react",
                        metadata={"phase": "start"}
                    ),
                    TimelineEvent(
                        sequence=0,
                        started_at=started_at,
                        since_start_ms=0.0,
                        duration_ms=0.0,
                        method="COMMIT",
                        url="react://root",
                        status=200,
                        status_text="finish",
                        page_ref=None,
                        page_title=None,
                        mime_type=None,
                        transfer_bytes=None,
                        body_method="React Commit",
                        bundle_name=None,
                        source="react",
                        metadata=metadata
                    )
                ])

        events.sort(key=lambda event: event.started_at)
        # We don't truncate on idle gap here because we want to preserve all commits relative to base time
        # But maybe we should if requested?
        # For now, let's skip truncation to keep it simple, or apply it if needed.
        
        return events

    def _build_component_map(self, snapshots: List[Any]) -> Dict[int, str]:
        mapping = {}
        for item in snapshots:
            # item is [id, info_dict]
            if isinstance(item, list) and len(item) >= 2:
                comp_id = item[0]
                info = item[1]
                name = info.get("displayName") or info.get("name") or "Anonymous"
                mapping[comp_id] = name
        return mapping

    def _get_top_components(self, commit: Dict[str, Any], component_map: Dict[int, str]) -> str:
        # fiberActualDurations: [[id, duration], ...]
        durations = commit.get("fiberActualDurations", [])
        if not durations:
            return ""
            
        # Sort by duration descending
        durations.sort(key=lambda x: x[1], reverse=True)
        
        top = []
        for item in durations[:3]: # Top 3
            comp_id = item[0]
            dur = item[1]
            name = component_map.get(comp_id, str(comp_id))
            top.append(f"{name} ({dur:.1f}ms)")
            
        return ", ".join(top)

    def _compute_total_duration(self, events: List[TimelineEvent]) -> float:
        if not events:
            return 0.0
        start = events[0].started_at
        end = max(event.started_at + timedelta(milliseconds=event.duration_ms) for event in events)
        return max((end - start).total_seconds() * 1000.0, 0.0)

def build_react_report(
    json_file: Path | str,
    base_time: datetime,
    *,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
) -> ExecutionReport:
    builder = ReactTimelineBuilder(
        Path(json_file),
        base_time,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
    )
    return builder.build()
