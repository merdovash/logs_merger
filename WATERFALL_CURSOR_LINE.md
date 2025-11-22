# Waterfall Chart - Interactive Features

## Vertical Cursor Line ✅

The waterfall chart now includes an **interactive vertical cursor line** that follows your mouse position.

### Features

- **Red vertical line** appears when you hover over the chart
- Shows **precise timestamp** on the x-axis
- **Spans the entire chart height** for easy alignment
- **Unified hover mode** shows all events at that timestamp

### Visual Behavior

When you move your mouse over the chart:
1. A **solid red vertical line** appears at the cursor position
2. The line extends from top to bottom of the chart
3. The **timestamp value** is highlighted on the x-axis
4. **All events** at that x-position show their tooltips simultaneously

### Configuration

The feature is implemented using Plotly's spike line functionality:

```javascript
xaxis: {
    showspikes: true,         // Enable spike lines
    spikemode: 'across',      // Span entire chart
    spikesnap: 'cursor',      // Follow cursor precisely
    spikecolor: '#e74c3c',    // Red color
    spikethickness: 2,        // 2px width
    spikedash: 'solid'        // Solid line style
}

hovermode: 'x unified'        // Show all tooltips at x-position
```

### Benefits

1. **Precise Time Reading**: Easily see exact timestamp values
2. **Event Alignment**: Visually align events that happen at similar times
3. **Comparison**: Compare durations across different event types
4. **Navigation**: Better spatial awareness when exploring the timeline

### Usage

No code changes needed - the feature is automatically enabled:

```python
from timeline_report import create_waterfall_chart

# Vertical cursor line is enabled by default
create_waterfall_chart(report, "timeline.html")
```

### Customization

You can customize the cursor line color if needed:

```python
# The spike line color is currently set to match the red theme
# Default: '#e74c3c' (red)
# You can modify this in waterfall.py if desired
```

## Technical Details

### Plotly Configuration

- **`showspikes: true`** - Enables the spike line feature
- **`spikemode: 'across'`** - Makes line span entire plot area
- **`spikesnap: 'cursor'`** - Line follows mouse cursor position
- **`spikecolor: '#e74c3c'`** - Sets red color for visibility
- **`spikethickness: 2`** - 2-pixel width for clear visibility
- **`spikedash: 'solid'`** - Solid line (vs dashed/dotted)

### Hover Mode

Changed from `'closest'` to `'x unified'`:
- **Old**: Only shows tooltip for closest bar
- **New**: Shows tooltips for ALL bars at the cursor's x-position
- **Benefit**: See multiple events at the same timestamp

## Visual Example

When hovering at ~500ms on the timeline:
```
X-axis shows: 500ms (highlighted)
Vertical red line at x=500
Tooltips show all events near 500ms timestamp
```

## Combining with Other Features

The cursor line works seamlessly with:
- ✅ Paired event visualization
- ✅ Chronological sorting
- ✅ Color-coded event types
- ✅ Interactive zoom/pan
- ✅ Tooltip details

---

**The vertical cursor line provides precise timestamp tracking for better timeline analysis!** 📍
