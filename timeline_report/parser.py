from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import urlparse

from .domain import ExecutionReport, MAX_IDLE_GAP_MS, TimelineEvent
from .constants import START, FINISH


class HarParsingError(Exception):
    """Raised when HAR parsing fails for any reason."""


class HarTimelineBuilder:
    """Builds a chronological execution report based on a HAR file."""

    def __init__(
        self,
        har_path: Path,
        *,
        idle_gap_ms: float = MAX_IDLE_GAP_MS,
        max_duration_ms: Optional[float] = None,
    ):
        """
        Initialize the builder.

        Args:
            har_path: Path to the HAR file.
            idle_gap_ms: Max idle gap.
            max_duration_ms: Max duration limit.
        """
        self.har_path = Path(har_path)
        self.idle_gap_ms = idle_gap_ms
        self.max_duration_ms = max_duration_ms

    def build(self) -> ExecutionReport:
        """Parse the HAR and build the execution report."""
        raw = self._load_har()
        raw_entries = raw.get("log", {}).get("entries")
        if not raw_entries:
            raise HarParsingError("HAR does not contain any entries under log.entries")

        page_lookup = self._build_page_lookup(raw.get("log", {}).get("pages", []))
        events = self._build_events(raw_entries, page_lookup)
        duration_ms = self._compute_total_duration(events)
        if self.max_duration_ms is not None:
            duration_ms = min(duration_ms, self.max_duration_ms)

        return ExecutionReport(
            source=self.har_path,
            generated_at=datetime.now(timezone.utc),
            duration_ms=duration_ms,
            pages=page_lookup,
            events=events,
        )

    def _load_har(self) -> Dict[str, Any]:
        """Load and parse the HAR JSON file."""
        if not self.har_path.exists():
            raise HarParsingError(f"HAR file not found: {self.har_path}")

        try:
            with self.har_path.open("r", encoding="utf-8") as fp:
                return json.load(fp)
        except json.JSONDecodeError as exc:
            raise HarParsingError(f"Invalid HAR JSON: {exc}") from exc

    def _build_page_lookup(self, pages_raw: Optional[Iterable[Dict[str, Any]]]) -> Dict[str, Dict[str, Any]]:
        """Create a lookup dictionary for pages by ID."""
        lookup: Dict[str, Dict[str, Any]] = {}
        if not pages_raw:
            return lookup

        for page in pages_raw:
            page_id = page.get("id")
            if not page_id:
                continue
            lookup[page_id] = {
                "title": page.get("title") or page_id,
                "startedDateTime": page.get("startedDateTime"),
                "id": page_id,
            }
        return lookup

    def _build_events(
        self,
        entries: Iterable[Dict[str, Any]],
        page_lookup: Dict[str, Dict[str, Any]],
    ) -> List[TimelineEvent]:
        """Convert HAR entries into timeline events."""
        parsed: List[TimelineEvent] = []
        for entry in entries:
            if not _should_include_entry(entry):
                continue
            try:
                started = _parse_datetime(entry["startedDateTime"])
            except (KeyError, ValueError) as exc:
                raise HarParsingError(f"Cannot parse startedDateTime in entry: {entry}") from exc

            duration_ms = _safe_float(entry.get("time", 0.0))
            request = entry.get("request", {})
            response = entry.get("response", {})
            method = request.get("method", "UNKNOWN")
            url = request.get("url", "n/a")
            status = response.get("status")
            status_text = response.get("statusText", "")
            page_ref = entry.get("pageref")
            page_title = page_lookup.get(page_ref, {}).get("title") if page_ref else None

            mime_type = (response.get("content") or {}).get("mimeType")
            transfer_bytes = _pick_transfer_size(response)
            body_method = _extract_body_method(request)
            bundle_name = _extract_bundle_name(request, response)
            request_uuid = _extract_request_uuid(response)

            metadata = {}
            host = urlparse(url).netloc
            if host:
                metadata["host"] = host
            if request_uuid:
                metadata["request_uuid"] = request_uuid

            start_metadata = {**metadata, "phase": START}
            finish_metadata = {**metadata, "phase": FINISH, "elapsed_ms": duration_ms}
            finish_time = started + timedelta(milliseconds=duration_ms)

            parsed.extend(
                [
                    TimelineEvent(
                        sequence=0,
                        started_at=started,
                        since_start_ms=0.0,
                        duration_ms=0.0,
                        method=method,
                        url=url,
                        status=None,
                        status_text=START,
                        page_ref=page_ref,
                        page_title=page_title,
                        mime_type=mime_type,
                        transfer_bytes=transfer_bytes,
                        body_method=body_method,
                        bundle_name=bundle_name,
                        source="ui",
                        metadata=start_metadata,
                    ),
                    TimelineEvent(
                        sequence=0,
                        started_at=finish_time,
                        since_start_ms=0.0,
                        duration_ms=0.0,
                        method=method,
                        url=url,
                        status=status,
                        status_text=status_text or FINISH,
                        page_ref=page_ref,
                        page_title=page_title,
                        mime_type=mime_type,
                        transfer_bytes=transfer_bytes,
                        body_method=body_method,
                        bundle_name=bundle_name,
                        source="ui",
                        metadata=finish_metadata,
                    ),
                ]
            )

        parsed.sort(key=lambda event: event.started_at)
        parsed = _truncate_on_idle_gap(parsed, self.idle_gap_ms)

        if not parsed:
            return parsed

        first = parsed[0].started_at
        limited: List[TimelineEvent] = []
        for event in parsed:
            since_start = (event.started_at - first).total_seconds() * 1000.0
            if self.max_duration_ms is not None and since_start > self.max_duration_ms:
                break
            event.sequence = len(limited) + 1
            event.since_start_ms = since_start
            limited.append(event)

        return limited

    def _compute_total_duration(self, events: List[TimelineEvent]) -> float:
        """Compute the total duration of the event sequence."""
        if not events:
            return 0.0
        start = events[0].started_at
        end = max(event.started_at + timedelta(milliseconds=event.duration_ms) for event in events)
        return max((end - start).total_seconds() * 1000.0, 0.0)


TZ = timezone(timedelta(hours=3))


def _parse_datetime(value: str) -> datetime:
    """Parse ISO format datetime string."""
    dt = datetime.fromisoformat(value)
    dt = dt.replace(tzinfo=TZ) + timedelta(hours=3)
    return dt


def _safe_float(raw: Any) -> float:
    """Safely convert a value to float, defaulting to 0.0."""
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 0.0


def _pick_transfer_size(response: Dict[str, Any]) -> Optional[int]:
    """Determine the transfer size from response data."""
    # Try various size fields in order of preference
    for candidate in ("_transferSize", "encodedBodySize", "bodySize"):
        size = response.get(candidate)
        if isinstance(size, (int, float)) and size > 0:
            return int(size)
    
    # Try content size
    content = response.get("content") or {}
    
    # Try compression info first (actual transferred size)
    compression = content.get("compression")
    if isinstance(compression, (int, float)) and compression >= 0:
        # compression field sometimes contains the compressed size
        return int(compression)
    
    # Try content size
    size = content.get("size")
    if isinstance(size, (int, float)) and size > 0:
        return int(size)
    
    return None


def _should_include_entry(entry: Dict[str, Any]) -> bool:
    """Determine if a HAR entry should be included in the report."""
    request = entry.get("request") or {}
    url = request.get("url")
    if not isinstance(url, str):
        return False
    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if not scheme:
        return True
    if scheme not in {"http", "https"}:
        return False
    
    # Exclude consumer tracking events
    if "consumertracking" in url.lower():
        return False
    
    return True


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


def _extract_body_method(request: Dict[str, Any]) -> Optional[str]:
    """Extract RPC method name from request body if present."""
    if request.get("method", "").upper() != "POST":
        return None

    post_data = request.get("postData") or {}
    text = post_data.get("text")
    if not isinstance(text, str):
        return None

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return None

    if isinstance(payload, dict):
        method = payload.get("method")
        if isinstance(method, str) and method:
            return method.strip() or None
    return None


def _extract_bundle_name(request: Dict[str, Any], response: Dict[str, Any]) -> Optional[str]:
    """Extract bundle/resource name from URL if it looks like a static resource."""
    if request.get("method", "").upper() != "GET":
        return None

    url = request.get("url")
    if not isinstance(url, str):
        return None

    parsed = urlparse(url)
    path = parsed.path or ""
    name = path.rsplit("/", 1)[-1]
    if not name:
        return None

    if not _looks_like_resource(name, response):
        return None

    return name


def _looks_like_resource(name: str, response: Dict[str, Any]) -> bool:
    """Check if the name or response mime type suggests a static resource."""
    resource_exts = {
        ".js",
        ".css",
        ".json",
        ".map",
        ".wasm",
        ".svg",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".ico",
        ".woff",
        ".woff2",
        ".ttf",
        ".otf",
        ".eot",
    }
    lowered = name.lower()
    for ext in resource_exts:
        if lowered.endswith(ext):
            return True

    mime = ((response.get("content") or {}).get("mimeType") or "").lower()
    if any(token in mime for token in ("javascript", "css", "font", "image", "json")):
        return True

    return False


def _extract_request_uuid(response: Dict[str, Any]) -> Optional[str]:
    """Extract request UUID from x-requestuuid response header."""
    headers = response.get("headers", [])
    if not headers:
        return None
    
    for header in headers:
        if not isinstance(header, dict):
            continue
        
        name = header.get("name", "")
        if name.lower() == "x-requestuuid":
            value = header.get("value")
            if isinstance(value, str) and value.strip():
                return value.strip()
    
    return None


def build_execution_report(
    har_file: Path | str,
    *,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
) -> ExecutionReport:
    """Convenience helper that parses a HAR file and returns ExecutionReport."""

    builder = HarTimelineBuilder(
        Path(har_file),
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
    )
    return builder.build()
