# Waterfall Chart - Paired Events Implementation

## Overview

The waterfall chart has been updated to show **duration bars between paired events** instead of showing individual events. This provides a clearer visualization of the actual time spans for different operations.

## Event Pairing Logic

The chart now groups events into the following pairs:

### 1. UI Events
- **Start Event**: `[ui][start]`
- **End Event**: `[ui][finish]`
- **Bar Shows**: Total UI request/response time
- **Example**: HTTP request from start to completion

### 2. Backend Queue Events
- **Start Event**: `[bl][queue]`
- **End Event**: `[bl][return]`
- **Bar Shows**: Time from queue entry to request return
- **Example**: Time a request spends waiting + executing + returning

### 3. Backend Execution Events
- **Start Event**: `[bl][start]`
- **End Event**: `[bl][finish]`
- **Bar Shows**: Actual backend execution time (worker time)
- **Example**: Pure server-side processing duration

### 4. React Render Events
- **Start Event**: `[react][start]`
- **End Event**: `[react][finish]`
- **Bar Shows**: React component render duration
- **Example**: Time for React to render/update a component

## Implementation Details

### Key Changes

1. **Added `_group_into_pairs()` Method**
   - Matches start and end events based on:
     - UI: `body_method` or `url`
     - Backend Queue: `body_method`
     - Backend Execution: `request_uuid`
     - React: `commit_id`

2. **Updated `_build_traces()` Method**
   - Now iterates over pairs instead of individual events
   - Calculates duration as: `end_time - start_time`
   - Sets bar position to start event time
   - Sets bar width to duration

3. **Phase Normalization**
   - Strips trailing whitespace from phase names
   - Handles constants like `"start "` (with space) vs `"start"`

### Bar Properties

Each waterfall bar now shows:
- **Start Time**: When the paired operation began
- **End Time**: When the paired operation completed
- **Duration**: Total time between start and end
- **Color**: Based on event source (UI/Backend/React)
- **Tooltip**: Detailed information including both start and end event data

## Example Output

From the test data (first 100 events):
- **6 UI pairs**: HTTP request/response cycles
- **4 Backend Queue pairs**: Queue → Return cycles  
- **4 Backend Execution pairs**: Start → Finish cycles
- **16 React pairs**: Component render cycles

Total: **30 bars** representing paired operations (vs 100 individual events)

## Benefits

1. **Clearer Visualization**: Shows actual operation durations
2. **Reduced Clutter**: 30 bars instead of 100 individual events
3. **Better Understanding**: Easy to see how long operations actually take
4. **Proper Semantics**: Bars represent work being done, not just event points

## Usage

The API remains the same - pairing happens automatically:

```python
from timeline_report import build_combined_report, create_waterfall_chart

report = build_combined_report("ui.har", "backend.csv", "react.json")
create_waterfall_chart(report, "timeline.html")
```

The generated chart will automatically show paired events!

## Hover Tooltips

Each bar's tooltip now includes:
- Event name/method
- **Start time** (when operation began)
- **End time** (when operation completed)
- **Duration** (total time span)
- Status codes (if applicable)
- Transfer sizes (if applicable)
- Network/queue delays (if applicable)

## Technical Notes

### Matching Logic

- **UI**: Pairs are matched by `body_method` or full `url`
- **Backend Queue**: Matches by `body_method` 
- **Backend Exec**: Matches by `request_uuid` for precision
- **React**: Matches by `commit_id` to track specific render cycles

### Unpaired Events

Events without matching pairs are **silently dropped** from the waterfall visualization. This includes:
- Start events without corresponding finish events
- React component detail events (type: `react-component`)
- Any orphaned events

This is intentional to keep the visualization clean and meaningful.

## Files Modified

- `timeline_report/waterfall.py`:
  - Added `_group_into_pairs()` method
  - Refactored `_build_traces()` to use pairs
  - Added phase normalization (`.strip()`)

## Testing

Run `test_pairs.py` to see which pairs are being created:
```bash
python test_pairs.py
```

Output shows pairs grouped by type with sample durations.

---

**The waterfall chart now correctly visualizes the duration between paired start/end events!**
