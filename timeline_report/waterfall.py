"""
Python API for creating interactive waterfall/timeline visualizations.

This module provides a clean API to generate HTML-based waterfall charts
using Plotly.js without requiring Python plotly installation.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Union, Tuple

# Gradient utilities for lighter, richer colors
def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert a hex color string to an (r, g, b) tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def _gradient_rgba(base_hex: str, idx: int, total: int) -> str:
    """Return an rgba color with increasing opacity for depth effect.

    idx is zero‑based, total is the number of bars.
    Opacity ranges from 0.6 to 0.95.
    """
    r, g, b = _hex_to_rgb(base_hex)
    alpha = 0.6 + 0.35 * (idx / max(total - 1, 1))
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"

from .domain import ExecutionReport, TimelineEvent
from .formatter import (
    _format_bytes,
    _format_description,
    _format_timestamp,
)


class WaterfallChart:
    """
    A waterfall/timeline chart visualization builder.
    
    This class provides a fluent API for creating interactive HTML waterfall
    charts from timeline events.
    
    Example:
        >>> from timeline_report import build_combined_report
        >>> from timeline_report.waterfall import WaterfallChart
        >>> 
        >>> report = build_combined_report("ui.har", "backend.csv", "react.json")
        >>> chart = WaterfallChart(report)
        >>> chart.set_colors(ui="#1e88e5", backend="#e53935")
        >>> chart.save("timeline.html")
    """
    
    # Default color scheme
    DEFAULT_COLORS = {
        "ui": "#007AFF",          # Apple blue
        "backend": "#FF3B30",     # Apple red
        "react": "#34C759",       # Apple green
        "react-component": "#8E8E93"  # Apple gray
    }
    
    def __init__(
        self,
        report: ExecutionReport,
        title: str = "Timeline Waterfall Report",
        limit: Optional[int] = None
    ):
        """
        Initialize a waterfall chart builder.
        
        Args:
            report: The execution report to visualize.
            title: The title for the chart.
            limit: Optional limit on number of events to display.
        """
        self.report = report
        self.title = title
        self.limit = limit
        self.colors = self.DEFAULT_COLORS.copy()
        self.height = None  # Auto-calculate by default
        self.show_legend = True
        self.show_stats = True
        
    def set_colors(self, **kwargs: str) -> WaterfallChart:
        """
        Set custom colors for event sources.
        
        Args:
            **kwargs: Color mappings (e.g., ui="#blue", backend="#red")
        
        Returns:
            Self for method chaining.
        
        Example:
            >>> chart.set_colors(ui="#1e88e5", backend="#e53935")
        """
        self.colors.update(kwargs)
        return self
    
    def set_height(self, height: Optional[int]) -> WaterfallChart:
        """
        Set custom chart height in pixels.
        
        Args:
            height: Height in pixels, or None for auto-calculation.
        
        Returns:
            Self for method chaining.
        """
        self.height = height
        return self
    
    def hide_legend(self) -> WaterfallChart:
        """Hide the color legend. Returns self for chaining."""
        self.show_legend = False
        return self
    
    def hide_stats(self) -> WaterfallChart:
        """Hide the statistics cards. Returns self for chaining."""
        self.show_stats = False
        return self
    
    def render(self) -> str:
        """
        Render the chart as an HTML string.
        
        Returns:
            Complete HTML document as a string.
        """
        events = self.report.events[:self.limit] if self.limit else self.report.events
        traces_data = self._build_traces(events)
        
        return self._build_html(
            traces_data=traces_data,
            source=str(self.report.source),
            duration_ms=self.report.duration_ms,
            worker_time_ms=self.report.total_worker_time_ms,
            overhead_ms=self.report.total_overhead_ms,
            rerender_ms=self.report.total_rerender_time_ms,
            num_events=len(traces_data)
        )
    
    def save(self, filepath: Union[str, Path]) -> Path:
        """
        Render and save the chart to an HTML file.
        
        Args:
            filepath: Output file path.
        
        Returns:
            Absolute path to the saved file.
        """
        filepath = Path(filepath)
        html_content = self.render()
        filepath.write_text(html_content, encoding='utf-8')
        return filepath.absolute()
    
    def _build_traces(self, events: List[TimelineEvent]) -> List[Dict]:
        """Build Plotly trace data from paired events."""
        # Group events into pairs
        pairs = self._group_into_pairs(events)
        
        # Sort pairs by start time (earliest first = top of chart)
        pairs.sort(key=lambda p: p["start"].since_start_ms)
        
        traces_data = []
        
        for pair_idx, pair_info in enumerate(pairs, start=1):
            start_event = pair_info["start"]
            end_event = pair_info["end"]
            pair_type = pair_info["type"]
            source = pair_info["source"]
            
            # Determine color based on source
            color = self.colors.get(source, "#95a5a6")
            opacity = 0.6 if source == "react-component" else 0.9
            
            # Calculate duration and position
            start_time = start_event.since_start_ms
            end_time = end_event.since_start_ms
            duration = end_time - start_time
            
            # Build event label
            event_name = start_event.body_method or start_event.bundle_name or start_event.url
            if len(event_name) > 50:
                event_name = event_name[:47] + "..."
            
            # Format label based on pair type
            if pair_type == "ui":
                label = f"[ui] {event_name}"
            elif pair_type == "backend_exec":
                label = f"[bl] {event_name}"
            elif pair_type == "backend_queue":
                label = f"[bl][queue→return] {event_name}"
            elif pair_type == "react":
                label = f"[react] {event_name}"
            else:
                label = event_name
            
            # Build hover text with detailed information
            hover_parts = [
                f"<b>{label}</b>",
                f"Start: {_format_timestamp(start_event)}",
                f"End: {_format_timestamp(end_event)}",
                f"Duration: {duration:.2f} ms",
            ]
            
            # Add type-specific info
            if start_event.status:
                hover_parts.append(f"Status: {start_event.status}")
            
            if end_event.transfer_bytes:
                hover_parts.append(f"Size: {_format_bytes(end_event)}")
                
            if start_event.metadata.get("ui_delay_ms"):
                hover_parts.append(f"Network delay: {start_event.metadata['ui_delay_ms']:.0f} ms")
                
            if start_event.metadata.get("queue_wait_ms"):
                hover_parts.append(f"Queue wait: {start_event.metadata['queue_wait_ms']:.0f} ms")
            
            # Add description if available
            description = _format_description(end_event)
            if description:
                hover_parts.append(f"Info: {description[:100]}")
            
            hover_text = "<br>".join(hover_parts)
            
            # Create trace with gradient color
            trace = {
                "x": [start_time],
                "y": [pair_idx],
                "base": [start_time],
                "width": [duration if duration > 0 else 0.5],
                "customdata": [label],
                "hovertext": [hover_text],
                "marker": {
                    "color": _gradient_rgba(color, pair_idx - 1, len(pairs)),
                    "opacity": 1.0,
                    "width": "8px",
                    "line": {"width": 0.5, "color": _gradient_rgba("#2c3e50", pair_idx - 1, len(pairs))}
                }
            }
            traces_data.append(trace)
        
        return traces_data
    
    def _group_into_pairs(self, events: List[TimelineEvent]) -> List[Dict]:
        """
        Group events into start-end pairs.
        
        Pairs:
        - [ui][start] and [ui][finish]
        - [bl][queue] and [bl][return]
        - [bl][start] and [bl][finish]
        - [react][start] and [react][finish]
        """
        pairs = []
        
        # Track pending start events waiting for their finish counterpart
        ui_pending = {}  # method -> start event
        backend_queue_pending = {}  # method -> queue event
        backend_start_pending = {}  # request_uuid -> start event
        react_pending = {}  # commit_id -> start event
        
        for event in events:
            source = event.source
            # Normalize phase by stripping whitespace
            phase = event.metadata.get("phase", "").strip()
            
            # Skip react-component events (they're not part of the pairing)
            if source == "react-component":
                continue
            
            # UI events: pair [start] with [finish]
            if source == "ui":
                method_key = event.body_method or event.url
                if phase == "start":
                    ui_pending[method_key] = event
                elif phase == "finish":
                    start_event = ui_pending.pop(method_key, None)
                    if start_event:
                        pairs.append({
                            "type": "ui",
                            "source": "ui",
                            "start": start_event,
                            "end": event
                        })
            
            # Backend events: pair [start] with [finish] and [queue] with [return]
            elif source == "backend":
                method_key = event.body_method
                req_uuid = event.metadata.get("request_uuid")
                
                if phase == "queue":
                    backend_queue_pending[method_key] = event
                elif phase == "return":
                    queue_event = backend_queue_pending.pop(method_key, None)
                    if queue_event:
                        pairs.append({
                            "type": "backend_queue",
                            "source": "backend",
                            "start": queue_event,
                            "end": event
                        })
                elif phase == "start":
                    if req_uuid:
                        backend_start_pending[req_uuid] = event
                elif phase == "finish":
                    if req_uuid:
                        start_event = backend_start_pending.pop(req_uuid, None)
                        if start_event:
                            pairs.append({
                                "type": "backend_exec",
                                "source": "backend",
                                "start": start_event,
                                "end": event
                            })
            
            # React events: pair [start] with [finish]
            elif source == "react":
                commit_id = event.metadata.get("commit_id")
                if commit_id:
                    if phase == "start":
                        react_pending[commit_id] = event
                    elif phase == "finish":
                        start_event = react_pending.pop(commit_id, None)
                        if start_event:
                            pairs.append({
                                "type": "react",
                                "source": "react",
                                "start": start_event,
                                "end": event
                            })
        
        return pairs
    
    def _build_html(
        self,
        traces_data: List[Dict],
        source: str,
        duration_ms: float,
        worker_time_ms: float,
        overhead_ms: float,
        rerender_ms: float,
        num_events: int
    ) -> str:
        """Build the complete HTML document."""
        
        # Build stats section if enabled
        stats_html = ""
        if self.show_stats:
            stats_html = f"""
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
"""
        
        # Build legend section if enabled
        legend_html = ""
        if self.show_legend:
            legend_html = f"""
        <div class="legend">
            <div class="legend-item">
                <div class="legend-color" style="background-color: {self.colors['ui']};"></div>
                <span>UI Events</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background-color: {self.colors['backend']};"></div>
                <span>Backend Events</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background-color: {self.colors['react']};"></div>
                <span>React Events</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background-color: {self.colors['react-component']};"></div>
                <span>React Components</span>
            </div>
        </div>
"""
        
        # Calculate chart height
        chart_height = self.height if self.height else max(600, num_events * 25)
        
        html_template = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{self.title}</title>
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
        <h1>{self.title}</h1>
        <p style="color: #7f8c8d;">Source: {source}</p>
        {stats_html}{legend_html}
        <div id="chart"></div>
    </div>
    
    <script>
        var traces = {json.dumps(traces_data)};
        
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
                zeroline: false,
                showspikes: true,
                spikemode: 'across',
                spikesnap: 'cursor',
                spikecolor: '#e74c3c',
                spikethickness: 2,
                spikedash: 'solid'
            }},
            yaxis: {{
                title: 'Event Sequence',
                showgrid: true,
                gridcolor: '#ecf0f1',
                autorange: 'reversed',
                zeroline: false
            }},
            height: {chart_height},
            margin: {{ l: 80, r: 40, t: 60, b: 60 }},
            hovermode: 'x unified',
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
</html>"""
        
        return html_template


def create_waterfall_chart(
    report: ExecutionReport,
    output_path: Optional[Union[str, Path]] = None,
    title: str = "Timeline Waterfall Report",
    limit: Optional[int] = None,
    **kwargs
) -> Union[str, Path]:
    """
    Convenience function to create a waterfall chart.
    
    Args:
        report: The execution report to visualize.
        output_path: Optional file path to save the chart. If None, returns HTML string.
        title: Chart title.
        limit: Optional limit on number of events.
        **kwargs: Additional options (colors, height, etc.)
    
    Returns:
        If output_path is provided, returns the absolute path to the saved file.
        Otherwise, returns the HTML content as a string.
    
    Example:
        >>> report = build_combined_report("ui.har", "backend.csv")
        >>> 
        >>> # Save to file
        >>> create_waterfall_chart(report, "timeline.html")
        >>> 
        >>> # Get HTML string
        >>> html = create_waterfall_chart(report)
        >>> 
        >>> # Customize colors
        >>> create_waterfall_chart(report, "timeline.html", 
        ...                        ui="#1e88e5", backend="#e53935")
    """
    chart = WaterfallChart(report, title=title, limit=limit)
    
    # Apply color customizations
    color_keys = {"ui", "backend", "react", "react-component"}
    colors = {k: v for k, v in kwargs.items() if k in color_keys}
    if colors:
        chart.set_colors(**colors)
    
    # Apply height if provided
    if "height" in kwargs:
        chart.set_height(kwargs["height"])
    
    # Apply visibility options
    if kwargs.get("hide_legend"):
        chart.hide_legend()
    if kwargs.get("hide_stats"):
        chart.hide_stats()
    
    # Render or save
    if output_path:
        return chart.save(output_path)
    else:
        return chart.render()
