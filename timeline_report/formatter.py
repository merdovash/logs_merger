from __future__ import annotations

import json
from typing import List, Optional, Tuple
from urllib.parse import urlparse

from .domain import ExecutionReport, TimelineEvent


def format_report(report: ExecutionReport, output_format: str, limit: Optional[int] = None) -> str:
    """
    Format the execution report into the specified format.

    Args:
        report: The execution report to format.
        output_format: The desired output format (table, markdown, json).
        limit: Optional limit on the number of events to include.
    """
    formatter = {
        "table": _format_table,
        "markdown": _format_markdown,
        "json": _format_json,
    }.get(output_format)

    if not formatter:
        raise ValueError(f"Unsupported output format: {output_format}")

    return formatter(report, limit=limit)


def _format_table(report: ExecutionReport, limit: Optional[int] = None) -> str:
    """Format the report as a plain text table."""
    headers, rows, widths = _prepare_table_data(report, limit)

    lines = []
    header_line = " | ".join(header.ljust(widths[idx]) for idx, header in enumerate(headers))
    separator = "-+-".join("-" * widths[idx] for idx in range(len(headers)))
    lines.append(header_line)
    lines.append(separator)
    for row in rows:
        lines.append(" | ".join(cell.ljust(widths[idx]) for idx, cell in enumerate(row)))

    footer = (
        f"\nTotal duration: {report.duration_ms:,.0f} ms\n"
        f"Total worker time: {report.total_worker_time_ms:,.0f} ms\n"
        f"Total overhead: {report.total_overhead_ms:,.0f} ms\n"
        f"Total rerender time: {report.total_rerender_time_ms:,.0f} ms"
    )
    return "\n".join(lines) + footer


def _format_markdown(report: ExecutionReport, limit: Optional[int] = None) -> str:
    """Format the report as a Markdown table."""
    headers, rows, widths = _prepare_table_data(report, limit)

    header_line = " | ".join(header.ljust(widths[idx]) for idx, header in enumerate(headers))
    separator = " | ".join("-" * widths[idx] for idx in range(len(headers)))
    lines = [header_line, separator]
    for row in rows:
        lines.append(" | ".join(cell.ljust(widths[idx]) for idx, cell in enumerate(row)))

    lines.append("")
    lines.append(f"Total duration: **{report.duration_ms:,.0f} ms**")
    lines.append(f"Total worker time: **{report.total_worker_time_ms:,.0f} ms**")
    lines.append(f"Total overhead: **{report.total_overhead_ms:,.0f} ms**")
    lines.append(f"Total rerender time: **{report.total_rerender_time_ms:,.0f} ms**")
    return "\n".join(lines)


def _prepare_table_data(
    report: ExecutionReport, limit: Optional[int] = None
) -> Tuple[List[str], List[List[str]], List[int]]:
    """Prepare headers, rows, and column widths for table formatting."""
    events = report.events[:limit] if limit else report.events
    headers = ["#", "timestamp", "t+ms", "dur", "event", "bytes", "description"]
    rows = [
        [
            str(event.sequence),
            _format_timestamp(event),
            f"{event.since_start_ms:,.0f}",
            _format_duration(event),
            _format_unified_event(event),
            _format_bytes(event),
            _format_description(event),
        ]
        for event in events
    ]

    widths = [len(header) for header in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    return headers, rows, widths


def _format_json(report: ExecutionReport, limit: Optional[int] = None) -> str:
    """Format the report as a JSON string."""
    if limit:
        limited = report.to_dict()
        limited["events"] = limited["events"][:limit]
        payload = limited
    else:
        payload = report.to_dict()
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _shorten(value: str, max_len: int) -> str:
    """Truncate a string to max_len, keeping the start and end."""
    if len(value) <= max_len:
        return value
    half = (max_len - 3) // 2
    return f"{value[:half]}...{value[-half:]}"


def _format_status(event: TimelineEvent) -> str:
    """Format the status code and text."""
    if event.status is None:
        if event.status_text:
            return event.status_text
        return "-"
    if event.status_text:
        return f"{event.status} {event.status_text}"
    return str(event.status)


def _format_bytes(event: TimelineEvent) -> str:
    """Format the transfer size in bytes, KB, or MB."""
    # Only show bytes for finish events (when transfer actually completes)
    if event.metadata.get("phase") != "finish":
        return "-"
    
    value = event.transfer_bytes
    if value is None:
        return "-"
    if value < 1024:
        return f"{value} B"
    kb = value / 1024
    if kb < 1024:
        return f"{kb:.1f} KB"
    mb = kb / 1024
    return f"{mb:.2f} MB"


def _format_duration(event: TimelineEvent) -> str:
    """Format the duration or delay in milliseconds."""
    if event.metadata.get("queue_wait_ms") is not None:
        return f"{event.metadata['queue_wait_ms']:,.0f}"
    if event.metadata.get("ui_delay_ms") is not None:
        return f"{event.metadata['ui_delay_ms']:,.0f}"

    elapsed = event.metadata.get("elapsed_ms") if event.metadata else None
    value = elapsed if isinstance(elapsed, (int, float)) else event.duration_ms
    if not value:
        return "-"
    return f"{value:,.0f}"


def _format_timestamp(event: TimelineEvent) -> str:
    """Format the exact timestamp of the event."""
    return event.started_at.strftime("%H:%M:%S.%f")[:-3]  # Show milliseconds


def _format_address(event: TimelineEvent) -> str:
    """Format the address/method column."""
    if event.body_method:
        if event.source == "backend" or event.source == "react-component":
            return f"  {event.body_method}"
        return event.body_method
    if event.bundle_name:
        return event.bundle_name
    return "-"


def _format_unified_event(event: TimelineEvent) -> str:
    """Format the unified event column (source + phase + address)."""
    if event.source == "react-component":
        # For react components, just show the indented name without [src][phase]
        name = _format_address(event)
        return name
    
    src = "bl" if event.source == "backend" else ("react" if event.source == "react" else "ui")
    phase = event.metadata.get("phase", "finish")
    # Display "finsh" instead of "finish"
    name = _format_address(event)
    return f"[{src}][{phase}]{name}"


def _format_url(event: TimelineEvent) -> str:
    """Format the URL, potentially humanizing resource paths."""
    display = event.url
    if event.bundle_name:
        friendly = _humanize_resource_url(display)
        if friendly:
            display = friendly
    return _shorten(display, max_len=180)


def _format_description(event: TimelineEvent) -> str:
    """Format description column - empty for backend events, UI method calls, and all finish events."""
    # Empty for all finish events (except React which might have info)
    if event.metadata.get("phase") == "finish":
        if event.source == "react":
            return event.metadata.get("top_components", "")
        return ""
    if event.source == "backend":
        return ""
    # Empty for UI method calls (RPC calls)
    if event.body_method:
        return ""
    # Show URL for UI resources (bundles, static files, etc.) on start events
    return _format_url(event)


def _humanize_resource_url(url: str) -> Optional[str]:
    """Attempt to make a resource URL more readable."""
    if not isinstance(url, str):
        return None
    parsed = urlparse(url)
    path = (parsed.path or "").lstrip("/")
    if not path:
        return None

    if path.startswith("static/resources/"):
        path = path[len("static/resources/") :]

    segments = [segment for segment in path.split("/") if segment]
    if not segments:
        return None

    segments[-1] = _strip_resource_name(segments[-1])
    return "/".join(segments)


def _strip_resource_name(name: str) -> str:
    """Remove extension from resource name."""
    if "." not in name:
        return name
    return name.split(".")[0]
