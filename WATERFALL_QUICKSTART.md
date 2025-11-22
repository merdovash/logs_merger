# Waterfall Chart API - Quick Reference

## Installation

No installation needed! The API uses Plotly.js via CDN.

## Basic Usage

```python
from timeline_report import build_combined_report, create_waterfall_chart

# Build report
report = build_combined_report("ui.har", "backend.csv")

# Create chart
create_waterfall_chart(report, "timeline.html")
```

## API Overview

### Two Ways to Use

1. **Simple Function** - `create_waterfall_chart()`
2. **Class API** - `WaterfallChart`

---

## Simple Function API

### Signature
```python
create_waterfall_chart(
    report,               # ExecutionReport
    output_path=None,     # Optional file path
    title="...",         # Chart title
    limit=None,          # Max events
    **kwargs             # Custom options
) -> str | Path
```

### Examples

**Save to file:**
```python
create_waterfall_chart(report, "timeline.html")
```

**Get HTML string:**
```python
html = create_waterfall_chart(report)
```

**Custom colors:**
```python
create_waterfall_chart(
    report, 
    "timeline.html",
    ui="#1e88e5",
    backend="#e53935",
    react="#43a047"
)
```

**Limit events:**
```python
create_waterfall_chart(report, "timeline.html", limit=100)
```

**Hide UI elements:**
```python
create_waterfall_chart(
    report, 
    "timeline.html",
    hide_legend=True,
    hide_stats=True
)
```

---

## Class API

### Signature
```python
chart = WaterfallChart(
    report,              # ExecutionReport
    title="...",        # Chart title
    limit=None          # Max events
)
```

### Methods (Chainable)

```python
chart.set_colors(ui="#...", backend="#...", react="#...")
chart.set_height(800)
chart.hide_legend()
chart.hide_stats()
chart.render()  # Returns HTML string
chart.save(path)  # Saves to file, returns Path
```

### Examples

**Method chaining:**
```python
(WaterfallChart(report, title="My Timeline")
    .set_colors(ui="#2196f3", backend="#f44336")
    .set_height(800)
    .save("timeline.html"))
```

**Step by step:**
```python
chart = WaterfallChart(report)
chart.set_colors(ui="#1e88e5", backend="#e53935")
chart.set_height(1000)
output = chart.save("timeline.html")
print(f"Saved to: {output}")
```

**Get HTML string:**
```python
chart = WaterfallChart(report)
html = chart.render()
# Do something with html string
```

---

## Color Customization

### Available Keys
- `ui` - UI events (default: #3498db blue)
- `backend` - Backend events (default: #e74c3c red)
- `react` - React events (default: #2ecc71 green)
- `react_component` - React components (default: #95a5a6 gray)

### Examples

**Material Design:**
```python
create_waterfall_chart(
    report, "timeline.html",
    ui="#2196f3",
    backend="#f44336",
    react="#4caf50"
)
```

**Custom palette:**
```python
chart.set_colors(
    ui="#00bcd4",
    backend="#ff5722",
    react="#8bc34a",
    react_component="#607d8b"
)
```

---

## Common Patterns

### Pattern 1: Generate and Open

```python
from timeline_report import build_combined_report, create_waterfall_chart
import webbrowser

report = build_combined_report("ui.har", "backend.csv")
path = create_waterfall_chart(report, "timeline.html")
webbrowser.open(str(path))
```

### Pattern 2: Multiple Views

```python
report = build_combined_report("ui.har", "backend.csv", "react.json")

# Full view
create_waterfall_chart(report, "full.html")

# Summary view (first 50)
create_waterfall_chart(report, "summary.html", limit=50)

# Minimal view
create_waterfall_chart(report, "minimal.html", 
                      hide_legend=True, hide_stats=True)
```

### Pattern 3: Web Integration

```python
from flask import Flask, Response
from timeline_report import build_combined_report, create_waterfall_chart

app = Flask(__name__)

@app.route("/timeline")
def timeline():
    report = build_combined_report("ui.har", "backend.csv")
    html = create_waterfall_chart(report)  # No path = string
    return Response(html, mimetype='text/html')
```

### Pattern 4: Batch Processing

```python
from pathlib import Path
from timeline_report import build_combined_report, WaterfallChart

data_dirs = Path("data").glob("*")

for dir in data_dirs:
    report = build_combined_report(
        dir / "ui.har",
        dir / "backend.csv"
    )
    WaterfallChart(report, title=dir.name).save(dir / "timeline.html")
    print(f"Generated: {dir.name}")
```

---

## Tips

✅ **DO:**
- Use high-contrast colors
- Limit events for large datasets
- Chain methods for cleaner code
- Reuse report for multiple charts

❌ **DON'T:**
- Use similar colors for different sources
- Include >10,000 events without limiting
- Modify report after creating chart

---

## Troubleshooting

**Chart doesn't render:**
- Check internet connection (needs CDN access)
- Verify file is UTF-8 encoded

**Wrong colors:**
- Use hex format: `#rrggbb`
- Check spelling: `ui`, not `UI`

**Too many events:**
- Use `limit` parameter
- Split into multiple charts

---

## Full Example

```python
from timeline_report import build_combined_report, WaterfallChart

# Build report
report = build_combined_report(
    "data/ui.har",
    "data/backend.csv",
    react_file="data/react.json",
    backend_offset_ms=-1380.0,
    react_offset_ms=36578.0
)

# Create custom chart
output = (WaterfallChart(report, title="Performance Timeline")
    .set_colors(
        ui="#1e88e5",
        backend="#e53935",
        react="#43a047"
    )
    .set_height(1000)
    .save("performance_timeline.html"))

print(f"Chart saved to: {output}")
```

---

For detailed documentation, see `WATERFALL_API.md`
For examples, run `python waterfall_api_examples.py`
