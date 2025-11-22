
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
        offset_ms: float = 0.0,
    ):
        """
        Initialize the builder.

        Args:
            json_path: Path to the React JSON log file.
            base_time: The base timestamp (navigation start) to align React events.
            idle_gap_ms: Max idle gap.
            max_duration_ms: Max duration limit.
            offset_ms: Time offset.
        """
        self.json_path = Path(json_path)
        self.base_time = base_time + timedelta(milliseconds=offset_ms)
        self.idle_gap_ms = idle_gap_ms
        self.max_duration_ms = max_duration_ms
        self.offset_ms = offset_ms

    def build(self) -> ExecutionReport:
        """Parse the React JSON and build the execution report."""
        data = self._load_json()
        events = self._build_events(data)
        
        duration_ms = self._compute_total_duration(events)
        if self.max_duration_ms is not None:
            duration_ms = min(duration_ms, self.max_duration_ms)

        return ExecutionReport(
            source=self.json_path,
            generated_at=datetime.now(timezone.utc),
            duration_ms=duration_ms,
            pages={},
            events=events,
        )

    def _load_json(self) -> Dict[str, Any]:
        """Load and parse the React JSON file."""
        if not self.json_path.exists():
            raise ReactParsingError(f"React log file not found: {self.json_path}")

        try:
            with self.json_path.open("r", encoding="utf-8") as fp:
                return json.load(fp)
        except json.JSONDecodeError as exc:
            raise ReactParsingError(f"Invalid React JSON: {exc}") from exc

    def _build_events(self, data: Dict[str, Any]) -> List[TimelineEvent]:
        """Convert React data into timeline events."""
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
                top_components_list, top_name = self._get_top_components(commit, component_map)
                
                # Generate a unique ID for this commit to pair start/finish events
                commit_id = f"commit_{id(commit)}_{timestamp}"
                
                metadata = {
                    "phase": "finish",
                    "elapsed_ms": duration,
                    "commit_id": commit_id,
                }
                
                # Adjust start time to be start of the commit
                commit_start = started_at - timedelta(milliseconds=duration)
                
                # Create start/finish events for the main commit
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
                        body_method=top_name,
                        bundle_name=None,
                        source="react",
                        metadata={"phase": "start", "commit_id": commit_id}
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
                        body_method=top_name,
                        bundle_name=None,
                        source="react",
                        metadata=metadata
                    )
                ])
                
                # Add individual events for top 3 components (indented)
                for comp_name, comp_duration in top_components_list:
                    events.append(
                        TimelineEvent(
                            sequence=0,
                            started_at=started_at,
                            since_start_ms=0.0,
                            duration_ms=comp_duration,
                            method="COMPONENT",
                            url="react://component",
                            status=None,
                            status_text="",
                            page_ref=None,
                            page_title=None,
                            mime_type=None,
                            transfer_bytes=None,
                            body_method=comp_name,
                            bundle_name=None,
                            source="react-component",
                            metadata={"phase": "component", "elapsed_ms": comp_duration}
                        )
                    )

        events.sort(key=lambda event: event.started_at)
        # We don't truncate on idle gap here because we want to preserve all commits relative to base time
        # But maybe we should if requested?
        # For now, let's skip truncation to keep it simple, or apply it if needed.
        
        return events

    def _build_component_map(self, snapshots: List[Any]) -> Dict[int, str]:
        """Map component IDs to their display names."""
        mapping = {}
        for item in snapshots:
            # item is [id, info_dict]
            if isinstance(item, list) and len(item) >= 2:
                comp_id = item[0]
                info = item[1]
                name = info.get("displayName") or info.get("name") or "Anonymous"
                mapping[comp_id] = name
        return mapping

    def _get_top_components(self, commit: Dict[str, Any], component_map: Dict[int, str]) -> Tuple[List[Tuple[str, float]], str]:
        """Identify the most expensive components in a commit."""
        # fiberActualDurations: [[id, duration], ...] - includes child render time
        # fiberSelfDurations: [[id, duration], ...] - own render time only
        actual_durations = commit.get("fiberActualDurations", [])
        self_durations = commit.get("fiberSelfDurations", [])
        
        if not actual_durations:
            return [], "React Commit"
            
        # Sort actual durations by duration descending (for event name)
        actual_durations_sorted = sorted(actual_durations, key=lambda x: x[1], reverse=True)
        
        # Sort self durations by duration descending (for description)
        self_durations_sorted = sorted(self_durations, key=lambda x: x[1], reverse=True)
        
        # Helper to check if component name should be ignored
        def should_ignore(name: str) -> bool:
            if name in ("Anonymous", "Context.Provider", "Controls-DataEnv/context:DataContext.Provider", "OLD_FONT"):
                return True
            # Ignore single-letter names (like "h", "C", etc.)
            if len(name) == 1:
                return True
            return False
        
        top = []
        top_name = "React Commit"  # Default fallback
        
        # Collect top 3 non-ignored components by self duration for component rows
        for item in self_durations_sorted:
            comp_id = item[0]
            dur = item[1]
            name = component_map.get(comp_id, str(comp_id))
            if not should_ignore(name):
                top.append((name, dur))
                if len(top) >= 3:
                    break
            
        # Find first non-ignored component by actual duration for the event name
        for item in actual_durations_sorted:
            comp_id = item[0]
            name = component_map.get(comp_id, str(comp_id))
            if not should_ignore(name):
                top_name = name
                break
            
        return top, top_name

    def _compute_total_duration(self, events: List[TimelineEvent]) -> float:
        """Compute the total duration of the event sequence."""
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
    offset_ms: float = 0.0,
) -> ExecutionReport:
    """
    Build a React execution report from a JSON file.

    Args:
        json_file: Path to the JSON file.
        base_time: Base timestamp for alignment.
        idle_gap_ms: Max idle gap.
        max_duration_ms: Max duration limit.
        offset_ms: Time offset.
    """
    builder = ReactTimelineBuilder(
        Path(json_file),
        base_time,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
        offset_ms=offset_ms,
    )
    return builder.build()
