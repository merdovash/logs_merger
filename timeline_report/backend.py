from __future__ import annotations

import argparse
import csv
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

from .domain import (
    ExecutionReport,
    MAX_IDLE_GAP_MS,
    TimelineEvent,
)
from .formatter import format_report
from .constants import START, FINISH, QUEUE, RETURN

COLUMNS = {
    "timestamp": "ВремяСобытия",
    "method": "ИмяМетода",
    "host": "ИмяХоста",
    "pool": "Пул",
    "message": "Сообщение",
    "duration": "ВыполнениеМсек",
    "request_uuid": "RequestUUID",
    "uuid": "UUID",
    "task_id": "НомерЗадачи",
    "session_id": "ИдСессии",
    "user": "Пользователь",
    "client": "Клиент",
    "traffic": "ТипТраффика",
}

STATUS_RE = re.compile(r"status:\s*(\d{3})(?:\s+([^\]\s]+[^\]]*))?", re.IGNORECASE)


class BackendParsingError(Exception):
    """Raised when backend log parsing fails."""


@dataclass
class BackendRow:
    timestamp: datetime
    method: str
    host: Optional[str]
    pool: Optional[str]
    message: str
    duration_ms: Optional[float]
    request_uuid: Optional[str]
    uuid: Optional[str]
    task_id: Optional[str]
    session_id: Optional[str]
    user: Optional[str]
    client: Optional[str]
    traffic: Optional[str]

    @property
    def key(self) -> Optional[str]:
        """Return a unique key for correlating start/finish events."""
        return self.request_uuid or self.uuid or self.task_id

    @property
    def phase(self) -> str:
        """Determine the phase of the event (start, finish, or other)."""
        normalized = self.message.lower()
        if "[start]" in normalized:
            return START
        if "[finish]" in normalized:
            return FINISH
        return "other"

    @property
    def status(self) -> Optional[int]:
        """Extract HTTP status code from the message if present."""
        match = STATUS_RE.search(self.message)
        if not match:
            return None
        try:
            return int(match.group(1))
        except ValueError:
            return None

    @property
    def status_text(self) -> str:
        """Extract status text from the message if present."""
        match = STATUS_RE.search(self.message)
        if not match:
            return ""
        return (match.group(2) or "").strip()


class BackendTimelineBuilder:
    """Build a chronological execution report based on backend CSV logs."""

    def __init__(
        self,
        csv_path: Path,
        *,
        idle_gap_ms: float = MAX_IDLE_GAP_MS,
        max_duration_ms: Optional[float] = None,
        allowed_methods: Optional[Set[str]] = None,
        offset_ms: float = 0.0,
    ):
        """
        Initialize the builder.

        Args:
            csv_path: Path to the backend CSV log file.
            idle_gap_ms: Max gap between events to consider them part of the same session.
            max_duration_ms: Optional limit on the total duration of the report.
            allowed_methods: Optional set of method names to include.
            offset_ms: Time offset to apply to all timestamps.
        """
        self.csv_path = Path(csv_path)
        self.idle_gap_ms = idle_gap_ms
        self.max_duration_ms = max_duration_ms
        self.allowed_methods = allowed_methods
        self.offset_ms = offset_ms

    def build(self) -> ExecutionReport:
        """Parse the CSV and build the execution report."""
        rows = self._load_rows()
        events = self._build_events(rows)
        duration_ms = _compute_total_duration(events)
        if self.max_duration_ms is not None:
            duration_ms = min(duration_ms, self.max_duration_ms)

        return ExecutionReport(
            source=self.csv_path,
            generated_at=datetime.now(timezone.utc),
            duration_ms=duration_ms,
            pages={},
            events=events,
        )

    def _load_rows(self) -> List[BackendRow]:
        """Read and parse rows from the CSV file."""
        if not self.csv_path.exists():
            raise BackendParsingError(f"Backend log file not found: {self.csv_path}")

        rows: List[BackendRow] = []
        with self.csv_path.open("r", encoding="utf-8-sig", newline="") as fp:
            reader = csv.DictReader(fp, delimiter=";")
            for raw in reader:
                first_cell = raw.get(COLUMNS["timestamp"])
                if first_cell and first_cell.strip().startswith("{"):
                    # trailing JSON with filters
                    continue
                if not any(value and value.strip() for value in raw.values()):
                    continue
                try:
                    rows.append(_parse_row(raw))
                except BackendParsingError:
                    continue
        return rows

    def _build_events(self, rows: Iterable[BackendRow]) -> List[TimelineEvent]:
        """Convert backend rows into timeline events, pairing start/finish entries."""
        pending_queues: Dict[str, BackendRow] = {}
        pending_workers: Dict[str, BackendRow] = {}
        pending_others: Dict[str, BackendRow] = {}
        events: List[TimelineEvent] = []
        offset_delta = timedelta(milliseconds=self.offset_ms)

        for row in rows:
            key = row.key
            if not key:
                continue

            if self.allowed_methods and row.method and row.method not in self.allowed_methods:
                continue

            is_queue_event = "[pd]" in row.message.lower()
            is_worker_event = "[w]" in row.message.lower()

            if row.phase == START:
                if is_queue_event:
                    pending_queues[key] = row
                elif is_worker_event:
                    pending_workers[key] = row
                else:
                    pending_others[key] = row
                continue

            if row.phase != FINISH:
                continue

            start_row = None
            if is_queue_event:
                start_row = pending_queues.pop(key, None)
            elif is_worker_event:
                start_row = pending_workers.pop(key, None)
            else:
                start_row = pending_others.pop(key, None)

            duration_ms = _resolve_duration(row, start_row)
            started_at = _resolve_start_time(row, start_row, duration_ms) + offset_delta
            finished_at = started_at + timedelta(milliseconds=duration_ms)

            metadata = _build_metadata(row, start_row, key)
            backend_method = _resolve_method(row, start_row)

            start_phase_label = QUEUE if is_queue_event else START
            finish_phase_label = RETURN if is_queue_event else FINISH
            
            display_method = backend_method
            if is_worker_event:
                display_method = f"  {backend_method}"

            queue_wait_ms = None
            if is_worker_event and key in pending_queues:
                pd_start_row = pending_queues[key]
                if start_row:
                    queue_wait_ms = (start_row.timestamp - pd_start_row.timestamp).total_seconds() * 1000.0

            start_meta = {**metadata, "phase": start_phase_label}
            if queue_wait_ms is not None:
                start_meta["queue_wait_ms"] = queue_wait_ms

            events.extend(
                [
                    _make_backend_event(
                        backend_method=display_method,
                        started_at=started_at,
                        status=None,
                        status_text=start_phase_label,
                        key=key,
                        metadata=start_meta,
                        elapsed_ms=None,
                    ),
                    _make_backend_event(
                        backend_method=display_method,
                        started_at=finished_at,
                        status=row.status,
                        status_text=row.status_text or finish_phase_label,
                        key=key,
                        metadata={**metadata, "phase": finish_phase_label},
                        elapsed_ms=duration_ms,
                    ),
                ]
            )

        events.sort(key=lambda event: event.started_at)
        events = _truncate_on_idle_gap(events, self.idle_gap_ms)

        if not events:
            return events

        first = events[0].started_at
        limited: List[TimelineEvent] = []
        for event in events:
            since = (event.started_at - first).total_seconds() * 1000.0
            if self.max_duration_ms is not None and since > self.max_duration_ms:
                break
            event.sequence = len(limited) + 1
            event.since_start_ms = since
            limited.append(event)
        return limited


def _parse_row(raw: Dict[str, Any]) -> BackendRow:
    """Parse a single CSV row into a BackendRow object."""
    timestamp_raw = (raw.get(COLUMNS["timestamp"]) or "").strip()
    if not timestamp_raw:
        raise BackendParsingError("Missing timestamp")
    timestamp = _parse_timestamp(timestamp_raw)

    duration_ms = _safe_float(raw.get(COLUMNS["duration"]))

    method = _normalize_method_name((raw.get(COLUMNS["method"]) or "").strip())

    return BackendRow(
        timestamp=timestamp,
        method=method,
        host=(raw.get(COLUMNS["host"]) or "").strip() or None,
        pool=(raw.get(COLUMNS["pool"]) or "").strip() or None,
        message=(raw.get(COLUMNS["message"]) or "").strip(),
        duration_ms=duration_ms,
        request_uuid=(raw.get(COLUMNS["request_uuid"]) or "").strip() or None,
        uuid=(raw.get(COLUMNS["uuid"]) or "").strip() or None,
        task_id=(raw.get(COLUMNS["task_id"]) or "").strip() or None,
        session_id=(raw.get(COLUMNS["session_id"]) or "").strip() or None,
        user=(raw.get(COLUMNS["user"]) or "").strip() or None,
        client=(raw.get(COLUMNS["client"]) or "").strip() or None,
        traffic=(raw.get(COLUMNS["traffic"]) or "").strip() or None,
    )


def _parse_timestamp(value: str) -> datetime:
    """Parse timestamp string from backend logs (UTC+3)."""
    # Backend logs are in UTC+3
    tz = timezone(timedelta(hours=3))
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.strptime(value, fmt)
            return dt.replace(tzinfo=tz)
        except ValueError:
            continue
    raise BackendParsingError(f"Invalid timestamp value: {value}")


def _safe_float(value: Any) -> Optional[float]:
    """Safely convert a value to float, handling commas and None."""
    if value is None:
        return None
    text = str(value).strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _normalize_method_name(method: str) -> str:
    """Normalize method name by removing numeric suffixes."""
    if "/" in method:
        base, suffix = method.rsplit("/", 1)
        if suffix.isdigit():
            return base
    return method


def _resolve_duration(row: BackendRow, start_row: Optional[BackendRow]) -> float:
    """Calculate duration based on row data or time difference with start row."""
    if row.duration_ms is not None:
        return row.duration_ms
    if start_row is not None:
        return max((row.timestamp - start_row.timestamp).total_seconds() * 1000.0, 0.0)
    return 0.0


def _resolve_start_time(row: BackendRow, start_row: Optional[BackendRow], duration_ms: float) -> datetime:
    """Determine the start time of the event."""
    if start_row is not None:
        return start_row.timestamp
    if duration_ms:
        return row.timestamp - timedelta(milliseconds=duration_ms)
    return row.timestamp


def _build_metadata(row: BackendRow, start_row: Optional[BackendRow], key: str) -> Dict[str, Any]:
    """Construct metadata dictionary from row and start_row."""
    metadata = {
        "host": row.host or (start_row.host if start_row else None),
        "pool": row.pool or (start_row.pool if start_row else None),
        "session_id": row.session_id or (start_row.session_id if start_row else None),
        "task_id": row.task_id or (start_row.task_id if start_row else None),
        "request_uuid": key,
        "user": row.user or (start_row.user if start_row else None),
        "client": row.client or (start_row.client if start_row else None),
        "traffic": row.traffic or (start_row.traffic if start_row else None),
    }
    return {k: v for k, v in metadata.items() if v}


def _resolve_method(row: BackendRow, start_row: Optional[BackendRow]) -> str:
    """Determine the method name, preferring the one from start_row."""
    return (start_row.method if start_row and start_row.method else row.method) or "UNKNOWN"


def _make_backend_event(
    *,
    backend_method: str,
    started_at: datetime,
    status: Optional[int],
    status_text: str,
    key: str,
    metadata: Dict[str, Any],
    elapsed_ms: Optional[float],
) -> TimelineEvent:
    """Create a TimelineEvent for a backend operation."""
    meta = dict(metadata)
    if elapsed_ms is not None:
        meta["elapsed_ms"] = elapsed_ms
    return TimelineEvent(
        sequence=0,
        started_at=started_at,
        since_start_ms=0.0,
        duration_ms=0.0,
        method="POST",
        url=_format_backend_url_simple(meta),
        status=status,
        status_text=status_text,
        page_ref=None,
        page_title=None,
        mime_type=None,
        transfer_bytes=None,
        body_method=backend_method or "UNKNOWN",
        bundle_name=None,
        source="backend",
        metadata=meta,
    )


def _format_backend_url_simple(metadata: Dict[str, Any]) -> str:
    """Format a simple backend URL for display."""
    host = metadata.get("host")
    if not host:
        return "backend://unknown"
    return f"backend://{host}"


def _truncate_on_idle_gap(events: List[TimelineEvent], max_gap_ms: float) -> List[TimelineEvent]:
    """Truncate the list of events if a large idle gap is encountered."""
    if not events or max_gap_ms <= 0:
        return events

    trimmed = [events[0]]
    prev = events[0]
    for event in events[1:]:
        gap = (event.started_at - prev.started_at).total_seconds() * 1000.0
        if gap > max_gap_ms:
            break
        trimmed.append(event)
        prev = event
    return trimmed


def _compute_total_duration(events: List[TimelineEvent]) -> float:
    """Compute the total duration of the event sequence."""
    if not events:
        return 0.0
    start = events[0].started_at
    end = max(event.started_at + timedelta(milliseconds=event.duration_ms) for event in events)
    return max((end - start).total_seconds() * 1000.0, 0.0)


def build_backend_report(
    csv_file: Path | str,
    *,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
    allowed_methods: Optional[Set[str]] = None,
    offset_ms: float = 0.0,
) -> ExecutionReport:
    """
    Build a backend execution report from a CSV file.

    Args:
        csv_file: Path to the CSV file.
        idle_gap_ms: Max idle gap.
        max_duration_ms: Max duration limit.
        allowed_methods: Set of allowed methods.
        offset_ms: Time offset.
    """
    builder = BackendTimelineBuilder(
        Path(csv_file),
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
        allowed_methods=allowed_methods,
        offset_ms=offset_ms,
    )
    return builder.build()


def render_backend_report(
    csv_file: Path | str,
    *,
    output_format: str = "table",
    limit: Optional[int] = None,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
    allowed_methods: Optional[Set[str]] = None,
    offset_ms: float = 0.0,
) -> str:
    """
    Render a backend report to a string.

    Args:
        csv_file: Path to the CSV file.
        output_format: Output format (table, markdown, json).
        limit: Max number of events to show.
        idle_gap_ms: Max idle gap.
        max_duration_ms: Max duration limit.
        allowed_methods: Set of allowed methods.
        offset_ms: Time offset.
    """
    report = build_backend_report(
        csv_file,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
        allowed_methods=allowed_methods,
        offset_ms=offset_ms,
    )
    return format_report(report, output_format, limit)


def main(argv: Optional[Iterable[str]] = None) -> int:
    """Main entry point for the backend report generator."""
    parser = argparse.ArgumentParser(
        description="Build a chronological execution report from backend CSV logs.",
    )
    parser.add_argument("csv_file", type=Path, help="Path to backend CSV log export")
    parser.add_argument(
        "-f",
        "--format",
        choices=("table", "markdown", "json"),
        default="table",
        help="Output format (default: table)",
    )
    parser.add_argument(
        "-l",
        "--limit",
        type=int,
        default=None,
        help="Limit number of events in textual/markdown output",
    )
    parser.add_argument(
        "--idle-gap",
        type=float,
        default=MAX_IDLE_GAP_MS,
        help=f"Stop the timeline when there is no activity for this many milliseconds (default: {int(MAX_IDLE_GAP_MS)})",
    )
    parser.add_argument(
        "--max-duration",
        type=float,
        default=None,
        help="Limit the considered execution window to N milliseconds (optional)",
    )
    parser.add_argument(
        "--method",
        action="append",
        default=None,
        help="Include only backend methods from this list (can be repeated)",
    )
    parser.add_argument(
        "--offset",
        type=float,
        default=0.0,
        help="Shift backend timestamps by N milliseconds (default: 0)",
    )

    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        builder = BackendTimelineBuilder(
            args.csv_file,
            idle_gap_ms=args.idle_gap,
            max_duration_ms=args.max_duration,
            allowed_methods=set(args.method) if args.method else None,
            offset_ms=args.offset,
        )
        report = builder.build()
    except BackendParsingError as exc:
        print(f"Failed to build backend report: {exc}")
        return 1

    print(format_report(report, args.format, args.limit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

