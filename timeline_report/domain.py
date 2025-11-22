from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

MAX_IDLE_GAP_MS = 3000.0


@dataclass(slots=True)
class TimelineEvent:
    """Represents a single timeline entry in chronological order."""

    sequence: int
    started_at: datetime
    since_start_ms: float
    duration_ms: float
    method: str
    url: str
    status: Optional[int]
    status_text: str
    page_ref: Optional[str]
    page_title: Optional[str]
    mime_type: Optional[str]
    transfer_bytes: Optional[int]
    body_method: Optional[str]
    bundle_name: Optional[str]
    source: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert the event to a dictionary."""
        return {
            "sequence": self.sequence,
            "started_at": self.started_at.isoformat(),
            "since_start_ms": self.since_start_ms,
            "duration_ms": self.duration_ms,
            "method": self.method,
            "url": self.url,
            "status": self.status,
            "status_text": self.status_text,
            "page_ref": self.page_ref,
            "page_title": self.page_title,
            "mime_type": self.mime_type,
            "transfer_bytes": self.transfer_bytes,
            "body_method": self.body_method,
            "bundle_name": self.bundle_name,
            "source": self.source,
            "metadata": self.metadata,
        }


@dataclass(slots=True)
class ExecutionReport:
    """Aggregate data about the execution timeline derived from a HAR file."""

    source: Path
    generated_at: datetime
    duration_ms: float
    total_worker_time_ms: float = 0.0
    total_overhead_ms: float = 0.0
    total_rerender_time_ms: float = 0.0
    pages: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    events: List[TimelineEvent] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert the report to a dictionary."""
        return {
            "source": str(self.source),
            "generated_at": self.generated_at.isoformat(),
            "duration_ms": self.duration_ms,
            "total_worker_time_ms": self.total_worker_time_ms,
            "total_overhead_ms": self.total_overhead_ms,
            "total_rerender_time_ms": self.total_rerender_time_ms,
            "pages": self.pages,
            "events": [event.to_dict() for event in self.events],
        }
