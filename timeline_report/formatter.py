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
        "html": _format_html,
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


def _format_html(report: ExecutionReport, limit: Optional[int] = None) -> str:
    """Format the report as an interactive HTML waterfall chart using Plotly.js."""
    events = report.events[:limit] if limit else report.events
    
    # Prepare data for waterfall chart
    traces_data = []
    colors = {
        "ui": "#3498db",      # Blue
        "backend": "#e74c3c",  # Red
        "react": "#2ecc71",    # Green
        "react-component": "#95a5a6"  # Gray
    }
    
    for event in events:
        # Determine event label
        event_label = _format_unified_event(event)
        
        # Get color based on source
        color = colors.get(event.source, "#95a5a6")
        
        # Make components slightly transparent
        opacity = 0.6 if event.source == "react-component" else 0.9
        
        # Build hover text with details
        hover_parts = [
            f"<b>{event_label}</b>",
            f"Time: {_format_timestamp(event)}",
            f"Duration: {event.duration_ms:.2f} ms",
        ]
        
        if event.status:
            hover_parts.append(f"Status: {event.status}")
        
        if event.transfer_bytes:
            hover_parts.append(f"Size: {_format_bytes(event)}")
            
        if event.metadata.get("ui_delay_ms"):
            hover_parts.append(f"Network delay: {event.metadata['ui_delay_ms']:.0f} ms")
            
        if event.metadata.get("queue_wait_ms"):
            hover_parts.append(f"Queue wait: {event.metadata['queue_wait_ms']:.0f} ms")
        
        description = _format_description(event)
        if description:
            hover_parts.append(f"Info: {description[:100]}")
        
        hover_text = "<br>".join(hover_parts)
        
        # Add trace for this event
        trace = {
            "x": [event.since_start_ms],
            "y": [event.sequence],
            "base": [event.since_start_ms],
            "width": [event.duration_ms if event.duration_ms > 0 else 0.5],
            "customdata": [event_label],
            "hovertext": [hover_text],
            "marker": {
                "color": color,
                "opacity": opacity,
                "line": {"width": 1, "color": "#2c3e50"}
            }
        }
        traces_data.append(trace)
    
    # Create HTML with embedded Plotly
    html_template = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Timeline Waterfall Report</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f6fa;
        }}
        .container {{
            max-width: 1600px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            margin-bottom: 10px;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        .stat-card:nth-child(2) {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }}
        .stat-card:nth-child(3) {{
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }}
        .stat-card:nth-child(4) {{
            background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
        }}
        .stat-label {{
            font-size: 12px;
            opacity: 0.9;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .stat-value {{
            font-size: 28px;
            font-weight: bold;
            margin-top: 5px;
        }}
        .legend {{
            display: flex;
            gap: 20px;
            margin: 20px 0;
            flex-wrap: wrap;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .legend-color {{
            width: 20px;
            height: 20px;
            border-radius: 4px;
            border: 1px solid #2c3e50;
        }}
        #chart {{
            margin-top: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>⚡ Timeline Waterfall Report</h1>
        <p style="color: #7f8c8d;">Source: {source}</p>
        
        <div class="stats">
            <div class="stat-card">
                <div class="stat-label">Total Duration</div>
                <div class="stat-value">{duration_ms:,.0f} ms</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Worker Time</div>
                <div class="stat-value">{worker_time_ms:,.0f} ms</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Overhead</div>
                <div class="stat-value">{overhead_ms:,.0f} ms</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Rerender Time</div>
                <div class="stat-value">{rerender_ms:,.0f} ms</div>
            </div>
        </div>
        
        <div class="legend">
            <div class="legend-item">
                <div class="legend-color" style="background-color: #3498db;"></div>
                <span>UI Events</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background-color: #e74c3c;"></div>
                <span>Backend Events</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background-color: #2ecc71;"></div>
                <span>React Events</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background-color: #95a5a6;"></div>
                <span>React Components</span>
            </div>
        </div>
        
        <div id="chart"></div>
    </div>
    
    <script>
        var traces = {traces_json};
        
        var data = traces.map(function(trace) {{
            return {{
                type: 'bar',
                orientation: 'h',
                x: trace.width,
                y: trace.y,
                base: trace.x,
                text: trace.customdata,
                hovertemplate: trace.hovertext + '<extra></extra>',
                marker: trace.marker,
                showlegend: false
            }};
        }});
        
        var layout = {{
            title: {{
                text: 'Event Timeline',
                font: {{ size: 16, color: '#2c3e50' }}
            }},
            xaxis: {{
                title: 'Time (ms)',
                showgrid: true,
                gridcolor: '#ecf0f1',
                zeroline: false
            }},
            yaxis: {{
                title: 'Event Sequence',
                showgrid: true,
                gridcolor: '#ecf0f1',
                autorange: 'reversed',
                zeroline: false
            }},
            height: Math.max(600, traces.length * 20),
            margin: {{ l: 80, r: 40, t: 60, b: 60 }},
            hovermode: 'closest',
            plot_bgcolor: '#fafafa',
            paper_bgcolor: 'white',
            font: {{ family: 'Segoe UI, sans-serif' }}
        }};
        
        var config = {{
            responsive: true,
            displayModeBar: true,
            displaylogo: false,
            modeBarButtonsToRemove: ['lasso2d', 'select2d']
        }};
        
        Plotly.newPlot('chart', data, layout, config);
    </script>
</body>
</html>
"""
    
    # Format the HTML
    html_output = html_template.format(
        source=str(report.source),
        duration_ms=report.duration_ms,
        worker_time_ms=report.total_worker_time_ms,
        overhead_ms=report.total_overhead_ms,
        rerender_ms=report.total_rerender_time_ms,
        traces_json=json.dumps(traces_data)
    )
    
    return html_output
