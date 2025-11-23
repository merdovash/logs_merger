"""Auto-calculation of time offsets for backend and React events."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import timedelta
from typing import Dict, List, Optional

from .constants import START, FINISH
from .domain import TimelineEvent


class OffsetCalculator(ABC):
    """Abstract base class for calculating time offsets."""

    @abstractmethod
    def calculate_offset(self, events: List[TimelineEvent]) -> float:
        """
        Calculate the offset in milliseconds for a specific event source.
        
        Args:
            events: List of all timeline events (UI, backend, React).
            
        Returns:
            Offset in milliseconds to apply to events.
        """
        ...


class BackendOffsetCalculator(OffsetCalculator):
    """
    Calculate backend_offset_ms to ensure all backend methods are strictly 
    inside their corresponding UI method calls.
    
    Rule: For each UI request that matches a backend request, we calculate 
    the minimum offset for backend timestamps so that every backend method 
    is strictly inside of its UI method call.
    """

    def calculate_offset(self, events: List[TimelineEvent]) -> float:
        """
        Calculate backend offset to align backend events inside UI events.
        
        Finds UI start/finish pairs and backend start/finish pairs, then
        calculates the minimum offset needed so backend events fit strictly
        within UI events.
        
        Args:
            events: List of all timeline events.
            
        Returns:
            Offset in milliseconds (typically negative to shift backend earlier).
        """
        # Build UI method boundaries: {method_name: (start_time, finish_time)}
        ui_boundaries: Dict[str, tuple] = {}
        
        ui_starts: Dict[str, TimelineEvent] = {}
        for event in events:
            req_uuid = event.metadata.get("request_uuid")
            if not req_uuid:
                continue
            if event.source == "ui" and event.body_method:
                if event.status_text == START:
                    ui_starts[req_uuid] = event
                elif event.status_text == FINISH:
                    start_event = ui_starts.get(req_uuid)
                    if start_event:
                        ui_boundaries[req_uuid] = (
                            start_event.started_at,
                            event.started_at
                        )
        
        # Build backend method boundaries: {method_name: (start_time, finish_time)}
        backend_boundaries: Dict[str, tuple] = {}
        
        backend_starts: Dict[str, TimelineEvent] = {}
        for event in events:
            if event.source == "backend" and event.body_method:
                phase = event.metadata.get("phase")
                req_uuid = event.metadata.get("request_uuid")
                
                if phase == START and req_uuid:
                    backend_starts[req_uuid] = event
                elif phase == FINISH and req_uuid:
                    start_event = backend_starts.get(req_uuid)
                    if start_event:
                        backend_boundaries[req_uuid] = (
                            start_event.started_at,
                            event.started_at
                        )
        
        # Match UI and backend methods and calculate required offset
        min_offset = 0.0
        
        for backend_method, (backend_start, backend_finish) in backend_boundaries.items():
            # Try exact match first
            ui_boundary = ui_boundaries.get(backend_method)
            
            # If not found, try matching by suffix
            if not ui_boundary:
                for ui_method, boundary in ui_boundaries.items():
                    if self._methods_match(backend_method, ui_method):
                        ui_boundary = boundary
                        break
            
            if ui_boundary:
                ui_start, ui_finish = ui_boundary
                
                # Calculate durations
                backend_duration = (backend_finish - backend_start).total_seconds() * 1000.0
                ui_duration = (ui_finish - ui_start).total_seconds() * 1000.0
                
                # Add small margins for visual separation (2ms on each side)
                margin_ms = 2.0
                
                if backend_duration + 2 * margin_ms <= ui_duration:
                    # Backend fits inside UI with margins
                    # Calculate offset to align starts with margin
                    offset_for_start = (ui_start - backend_start).total_seconds() * 1000.0 + margin_ms
                    
                    # Calculate offset to align finishes with margin  
                    offset_for_finish = (ui_finish - backend_finish).total_seconds() * 1000.0 - margin_ms
                    
                    # Take the more restrictive constraint
                    required_offset = max(offset_for_start, offset_for_finish)
                else:
                    # Backend is longer than UI - center it within UI boundaries
                    ui_center = ui_start + (ui_finish - ui_start) / 2
                    backend_center = backend_start + (backend_finish - backend_start) / 2
                    
                    # Offset to align centers
                    required_offset = (ui_center - backend_center).total_seconds() * 1000.0
                
                min_offset = min(min_offset, required_offset)
        
        return min_offset

    def _methods_match(self, method1: str, method2: str) -> bool:
        """Check if two method names match (exact or suffix match)."""
        if method1 == method2:
            return True
        return method1.endswith(f".{method2}") or method2.endswith(f".{method1}")


class ReactOffsetCalculator(OffsetCalculator):
    """
    Calculate react_offset_ms to ensure proper timing of React rerenders.
    
    Rules:
    1. The biggest rerender should start after the finish of the UI method 
       that contains "ПрочитатьДляУчастника".
    2. All other rerenders should not start before the start of the first 
       UI method call.
    """

    def calculate_offset(self, events: List[TimelineEvent]) -> float:
        """
        Calculate React offset to align rerenders with UI events.
        
        Args:
            events: List of all timeline events.
            
        Returns:
            Offset in milliseconds.
        """
        # Find the finish time of UI method containing "ПрочитатьДляУчастника"
        participant_read_finish: Optional[float] = None
        
        for event in events:
            if (event.source == "ui" and 
                event.body_method and 
                "ПрочитатьДляУчастника" in event.body_method and
                event.status_text == FINISH):
                participant_read_finish = event.started_at.timestamp() * 1000.0
                break
        
        # Find the start time of the first UI method call
        first_ui_start: Optional[float] = None
        
        for event in events:
            if event.source == "ui" and event.status_text == START:
                first_ui_start = event.started_at.timestamp() * 1000.0
                break
        
        # Find all React rerender events and identify the biggest one
        rerenders: List[tuple] = []  # (commit_id, start_time, duration)
        react_starts: Dict[str, float] = {}
        
        for event in events:
            if event.source == "react":
                phase = event.metadata.get("phase")
                commit_id = event.metadata.get("commit_id")
                
                if phase == "start" and commit_id:
                    react_starts[commit_id] = event.started_at.timestamp() * 1000.0
                elif phase == "finish" and commit_id:
                    start_time = react_starts.get(commit_id)
                    if start_time:
                        finish_time = event.started_at.timestamp() * 1000.0
                        duration = finish_time - start_time
                        rerenders.append((commit_id, start_time, duration))
        
        if not rerenders:
            return 0.0
        
        # Find biggest rerender by duration
        biggest_rerender = max(rerenders, key=lambda x: x[2])
        biggest_rerender_start = biggest_rerender[1]
        
        # Find earliest rerender start
        earliest_rerender_start = min(r[1] for r in rerenders)
        
        # Calculate required offsets
        offset1 = 0.0
        offset2 = 0.0
        
        # Rule 1: Biggest rerender should start after participant read finish
        if participant_read_finish is not None:
            offset1 = participant_read_finish - biggest_rerender_start
        
        # Rule 2: Earliest rerender should not start before first UI start
        if first_ui_start is not None:
            offset2 = first_ui_start - earliest_rerender_start
        
        # Use the maximum offset to satisfy both constraints
        return max(offset1, offset2)


def apply_offset_to_events(
    events: List[TimelineEvent],
    source: str,
    offset_ms: float
) -> None:
    """
    Apply a time offset to all events from a specific source.
    
    Updates started_at, duration, and since_start_ms (t+ms) for matching events.
    
    Args:
        events: List of timeline events to modify in-place.
        source: Source identifier (e.g., "backend", "react").
        offset_ms: Offset in milliseconds to apply.
    """
    if offset_ms == 0.0:
        return
    
    offset_delta = timedelta(milliseconds=offset_ms)
    
    # First pass: adjust timestamps
    for event in events:
        if event.source == source:
            event.started_at += offset_delta
    
    # Second pass: recalculate since_start_ms based on new ordering
    if events:
        events.sort(key=lambda e: e.started_at)
        first_start = events[0].started_at
        
        for idx, event in enumerate(events, start=1):
            event.sequence = idx
            event.since_start_ms = (event.started_at - first_start).total_seconds() * 1000.0


def calculate_and_apply_offsets(events: List[TimelineEvent]) -> Dict[str, float]:
    """
    Calculate and apply all necessary offsets to the events.
    
    Args:
        events: List of timeline events to modify in-place.
        
    Returns:
        Dictionary with calculated offsets: {"backend": float, "react": float}
    """
    backend_calculator = BackendOffsetCalculator()
    react_calculator = ReactOffsetCalculator()
    
    backend_offset = backend_calculator.calculate_offset(events)
    react_offset = react_calculator.calculate_offset(events)
    
    # Apply offsets
    apply_offset_to_events(events, "backend", backend_offset)
    apply_offset_to_events(events, "react", react_offset)
    
    return {
        "backend": backend_offset,
        "react": react_offset
    }
