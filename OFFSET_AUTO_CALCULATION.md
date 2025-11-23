# Offset Auto-Calculation Implementation

## Overview

This implementation introduces automatic calculation of `backend_offset_ms` and `react_offset_ms` to properly synchronize timeline events from different sources (UI, backend, React).

## Key Changes

### 1. New Module: `offset.py`

Created a new module `timeline_report/offset.py` with a class hierarchy for offset calculation:

#### Class Hierarchy

- **`OffsetCalculator`** (Abstract Base Class)
  - Defines the interface for all offset calculators
  - Abstract method: `calculate_offset(events: List[TimelineEvent]) -> float`

- **`BackendOffsetCalculator`** (Concrete Implementation)
  - **Rule**: Ensures all backend methods are strictly inside their corresponding UI method calls
  - **Algorithm**:
    1. Builds UI method boundaries (start/finish pairs)
    2. Builds backend method boundaries (start/finish pairs)
    3. Matches UI and backend methods (exact match or suffix match)
    4. Calculates minimum offset needed so backend events fit within UI events
  
- **`ReactOffsetCalculator`** (Concrete Implementation)
  - **Rules**:
    1. The biggest rerender should start after the finish of the UI method containing "ПрочитатьДляУчастника"
    2. All other rerenders should not start before the start of the first UI method call
  - **Algorithm**:
    1. Finds the finish time of "ПрочитатьДляУчастника" UI method
    2. Finds the start time of the first UI method call
    3. Identifies all React rerenders and finds the biggest one by duration
    4. Calculates offsets to satisfy both constraints

#### Helper Functions

- **`apply_offset_to_events(events, source, offset_ms)`**
  - Applies time offset to all events from a specific source
  - Updates `started_at`, `sequence`, and `since_start_ms` fields
  - Re-sorts events chronologically after offset application

- **`calculate_and_apply_offsets(events)`**
  - Main entry point for offset calculation
  - Creates calculators for backend and React
  - Applies calculated offsets to events
  - Returns dictionary with calculated offsets

### 2. Updated `report.py`

#### Function Signature Changes

**`build_combined_report()`**:
- Removed parameters: `backend_offset_ms`, `react_offset_ms`
- Now calculates offsets automatically after merging reports

**`render_combined_report()`**:
- Removed parameters: `backend_offset_ms`, `react_offset_ms`
- Offsets are calculated automatically

#### New Function

**`_recalculate_totals(report)`**:
- Recalculates all metrics after offset adjustments
- Updates: UI delays, worker time, overhead, rerender time
- Returns updated `ExecutionReport` with new totals

#### Workflow Changes

The new workflow in `build_combined_report()`:

1. Build individual reports (HAR, backend, React) with zero offsets
2. Merge reports into combined report
3. **Auto-calculate and apply offsets** ← NEW
4. Re-sort and re-sequence events
5. **Recalculate totals** ← NEW
6. Return final report

## Benefits

1. **Simpler API**: Users no longer need to manually specify offsets
2. **Automatic Synchronization**: Events are properly aligned based on defined rules
3. **Maintainable**: Clear class hierarchy makes it easy to understand and extend
4. **Accurate Metrics**: Totals are recalculated after offset application

## Usage

```python
from timeline_report.files import FolderFileProvider
from timeline_report.report import build_combined_report

# No need to specify offsets anymore!
provider = FolderFileProvider("path/to/folder")
report = build_combined_report(provider)
```

## Testing

Run the test script:

```bash
python test_offset_auto.py
```

This will build a combined report with auto-calculated offsets and display statistics.
