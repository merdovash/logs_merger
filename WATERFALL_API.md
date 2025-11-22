# Waterfall Chart API Documentation

A Python API for creating beautiful, interactive timeline waterfall visualizations without requiring external dependencies.

## Features

- 🎨 **Customizable colors** for different event types
- 📊 **Interactive charts** with zoom, pan, and hover tooltips
- 🔧 **Fluent API** for easy configuration
- 📁 **No external dependencies** - uses Plotly.js via CDN
- 🚀 **Simple and intuitive** interface

## Quick Start

### Basic Usage

```python
from timeline_report import build_combined_report, create_waterfall_chart

# Build your report
report = build_combined_report("ui.har", "backend.csv", "react.json")

# Create waterfall chart
create_waterfall_chart(report, "timeline.html")
```

That's it! Open `timeline.html` in your browser to see the interactive visualization.

## API Reference

### `create_waterfall_chart()`

Convenience function for quick chart creation.

```python
def create_waterfall_chart(
    report: ExecutionReport,
    output_path: Optional[Union[str, Path]] = None,
    title: str = "Timeline Waterfall Report",
    limit: Optional[int] = None,
    **kwargs
) -> Union[str, Path]
```

**Parameters:**
- `report`: ExecutionReport - The report to visualize
- `output_path`: Optional file path to save HTML. If None, returns HTML string
- `title`: Chart title (default: "Timeline Waterfall Report")
- `limit`: Optional limit on number of events to display
- `**kwargs`: Additional options (see below)

**Keyword Arguments:**
- `ui`, `backend`, `react`, `react-component`: Custom color hex codes
- `height`: Custom chart height in pixels
- `hide_legend`: Boolean to hide the color legend
- `hide_stats`: Boolean to hide statistics cards

**Returns:**
- If `output_path` provided: Path object to saved file
- Otherwise: HTML string

**Examples:**

```python
# Save to file
path = create_waterfall_chart(report, "timeline.html")

# Get HTML string
html = create_waterfall_chart(report)

# Customize colors
create_waterfall_chart(
    report, 
    "timeline.html",
    ui="#1e88e5",
    backend="#e53935"
)

# Limit events
create_waterfall_chart(report, "timeline.html", limit=100)
```

### `WaterfallChart` Class

Advanced API with fluent interface for full control.

```python
class WaterfallChart:
    def __init__(
        self,
        report: ExecutionReport,
        title: str = "Timeline Waterfall Report",
        limit: Optional[int] = None
    )
```

**Methods:**

#### `set_colors(**kwargs) -> WaterfallChart`

Set custom colors for event sources. Returns self for chaining.

```python
chart.set_colors(
    ui="#3498db",
    backend="#e74c3c",
    react="#2ecc71",
    react_component="#95a5a6"
)
```

#### `set_height(height: Optional[int]) -> WaterfallChart`

Set chart height in pixels. Returns self for chaining.

```python
chart.set_height(800)
```

#### `hide_legend() -> WaterfallChart`

Hide the color legend. Returns self for chaining.

```python
chart.hide_legend()
```

#### `hide_stats() -> WaterfallChart`

Hide the statistics cards. Returns self for chaining.

```python
chart.hide_stats()
```

#### `render() -> str`

Render chart as HTML string.

```python
html_content = chart.render()
```

#### `save(filepath: Union[str, Path]) -> Path`

Save chart to HTML file. Returns absolute path.

```python
output_path = chart.save("timeline.html")
```

## Usage Examples

### Example 1: Basic Chart

```python
from timeline_report import build_combined_report, create_waterfall_chart

report = build_combined_report("ui.har", "backend.csv")
create_waterfall_chart(report, "timeline.html")
```

### Example 2: Custom Colors

```python
from timeline_report import build_combined_report, create_waterfall_chart

report = build_combined_report("ui.har", "backend.csv", "react.json")

create_waterfall_chart(
    report,
    "custom_timeline.html",
    title="Custom Color Timeline",
    ui="#1e88e5",       # Material Blue
    backend="#e53935",  # Material Red
    react="#43a047"     # Material Green
)
```

### Example 3: Fluent API

```python
from timeline_report import build_combined_report, WaterfallChart

report = build_combined_report("ui.har", "backend.csv", "react.json")

chart = WaterfallChart(report, title="Advanced Timeline")
chart.set_colors(ui="#0288d1", backend="#d32f2f", react="#388e3c")
chart.set_height(1000)
chart.save("advanced.html")
```

### Example 4: Method Chaining

```python
from timeline_report import build_combined_report, WaterfallChart

report = build_combined_report("ui.har", "backend.csv")

output = (WaterfallChart(report, title="Clean Timeline")
    .set_colors(ui="#2196f3", backend="#f44336")
    .set_height(800)
    .hide_legend()
    .save("clean.html"))

print(f"Saved to: {output}")
```

### Example 5: Get HTML String

```python
from timeline_report import build_combined_report, create_waterfall_chart

report = build_combined_report("ui.har", "backend.csv")

# Get HTML as string (don't save to file)
html = create_waterfall_chart(report)

# Now you can:
# - Send via email
# - Embed in another page
# - Store in database
# - Return from web API
print(f"Generated {len(html)} bytes of HTML")
```

### Example 6: Minimal Chart

```python
from timeline_report import build_combined_report, WaterfallChart

report = build_combined_report("ui.har", "backend.csv")

(WaterfallChart(report, title="Minimal Timeline")
    .hide_legend()
    .hide_stats()
    .save("minimal.html"))
```

### Example 7: Multiple Variations

```python
from timeline_report import build_combined_report, WaterfallChart

# Build report once
report = build_combined_report("ui.har", "backend.csv", "react.json")

# Create multiple views
variations = [
    ("full_timeline.html", "Full Timeline", None),
    ("first_100.html", "First 100 Events", 100),
    ("first_50.html", "First 50 Events", 50),
]

for filename, title, limit in variations:
    WaterfallChart(report, title=title, limit=limit).save(filename)
```

## Color Customization

### Default Colors

```python
DEFAULT_COLORS = {
    "ui": "#3498db",          # Blue
    "backend": "#e74c3c",     # Red
    "react": "#2ecc71",       # Green
    "react-component": "#95a5a6"  # Gray
}
```

### Custom Color Schemes

**Material Design:**
```python
chart.set_colors(
    ui="#2196f3",      # Blue
    backend="#f44336", # Red
    react="#4caf50"    # Green
)
```

**Vibrant:**
```python
chart.set_colors(
    ui="#00bcd4",      # Cyan
    backend="#ff5722", # Deep Orange
    react="#8bc34a"    # Light Green
)
```

**Monochrome:**
```python
chart.set_colors(
    ui="#455a64",
    backend="#78909c",
    react="#90a4ae"
)
```

## Chart Features

### Interactive Elements

- **Hover tooltips**: Show detailed event information
- **Zoom**: Scroll to zoom in/out
- **Pan**: Click and drag to navigate
- **Reset**: Double-click to reset view

### Displayed Information

**Summary Statistics:**
- Total Duration
- Worker Time
- Overhead
- Rerender Time

**Event Details (in tooltips):**
- Event name and type
- Exact timestamp
- Duration
- HTTP status (if applicable)
- Transfer size (if applicable)
- Network delays
- Queue wait times

## Complete Example Script

See `waterfall_api_examples.py` for a comprehensive demonstration of all API features.

Run it with:
```bash
python waterfall_api_examples.py
```

## Integration

### Use in Scripts

```python
#!/usr/bin/env python3
from timeline_report import build_combined_report, create_waterfall_chart

def generate_report(har_file, backend_file):
    report = build_combined_report(har_file, backend_file)
    return create_waterfall_chart(report, "output.html")

if __name__ == "__main__":
    generate_report("data/ui.har", "data/backend.csv")
```

### Use in Web Applications

```python
from flask import Flask, Response
from timeline_report import build_combined_report, create_waterfall_chart

app = Flask(__name__)

@app.route("/timeline")
def timeline():
    report = build_combined_report("ui.har", "backend.csv")
    html = create_waterfall_chart(report)  # No output_path = returns string
    return Response(html, mimetype='text/html')
```

### Use as Library

```python
# In your analysis pipeline
from timeline_report import build_combined_report, WaterfallChart

def analyze_performance(data_dir):
    report = build_combined_report(
        f"{data_dir}/ui.har",
        f"{data_dir}/backend.csv"
    )
    
    # Generate visualization
    chart_path = WaterfallChart(report).save(f"{data_dir}/timeline.html")
    
    # Continue with your analysis
    return {
        "chart": str(chart_path),
        "duration": report.duration_ms,
        "events": len(report.events)
    }
```

## Tips and Best Practices

1. **Performance**: For large datasets (>10,000 events), use the `limit` parameter
2. **Colors**: Use high-contrast colors for better readability
3. **File Naming**: Use descriptive names to distinguish different reports
4. **Chaining**: Use fluent API for cleaner, more maintainable code
5. **Reusability**: Build report once, create multiple chart variations

## Troubleshooting

**Chart doesn't render:**
- Ensure you have internet connection (Plotly.js loads from CDN)
- Check browser console for JavaScript errors
- Verify HTML file is properly encoded as UTF-8

**Colors don't apply:**
- Ensure color codes are valid hex format (e.g., "#1e88e5")
- Check spelling of event source names

**Large file size:**
- Use `limit` parameter to reduce events
- Consider splitting into multiple smaller charts

## License

This API is part of the timeline_report package.
