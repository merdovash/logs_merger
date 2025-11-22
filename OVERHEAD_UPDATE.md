# Overhead Calculation Update

## Summary
Updated the overhead calculation to include the time between `[bl][return]` and `[ui][finish]` events.

## What Changed

### Previously, overhead included:
1. **Network delay**: Time from `[ui][start]` to `[bl][queue]` (stored as `ui_delay_ms`)
2. **Queue wait**: Time from `[bl][queue]` to `[bl][start]` (stored as `queue_wait_ms`)
3. **Response time** (worker operations only): Time from `[bl][finish]` to `[ui][finish]`

### Now, overhead also includes:
4. **Response time** (queue operations): Time from `[bl][return]` to `[ui][finish]`

## Technical Details

### Event Flow
- **Queue operations** (e.g., PD events):
  - `[bl][queue]` → `[bl][return]`
  - The overhead now includes: `[bl][return]` → `[ui][finish]`

- **Worker operations** (e.g., Worker events):
  - `[bl][start]` → `[bl][finish]`
  - The overhead continues to include: `[bl][finish]` → `[ui][finish]`

### Code Changes
Modified `d:\har\parser\src\timeline_report\report.py`:

1. **Added import**:
   ```python
   from .constants import START, QUEUE, FINISH, RETURN
   ```

2. **Added tracking dictionary**:
   ```python
   backend_returns: Dict[str, datetime] = {}
   ```

3. **Track return events**:
   ```python
   elif phase == RETURN:
       # Track return events (from queue operations)
       if event.body_method:
           backend_returns[event.body_method] = event.started_at
   ```

4. **Updated overhead calculation**:
   - Now checks for `[bl][return]` events first (queue operations)
   - Falls back to `[bl][finish]` events (worker operations) if no return found
   - Calculates response time from whichever backend completion event is found

## Example
From the test output:
```
22 | 09:06:38.308 | 464 | 456 | [bl][finish]    .TransferToAccount  | -       |
23 | 09:06:38.309 | 465 | 458 | [bl][return]  .TransferToAccount    | -       |
24 | 09:06:38.336 | 492 | 492 | [ui][finish].TransferToAccount      | 718 B   |
```

The overhead now includes:
- Time from `[bl][return]` (at 465ms) to `[ui][finish]` (at 492ms) = **27ms**

This captures the full round-trip overhead, including both queue and network response times.

## Verification
Run the demo to verify:
```bash
python waterfall_demo.py
python main.py --format markdown --limit 50
```

The total overhead is now displayed in:
- HTML waterfall charts (statistics card)
- Markdown reports (summary line)
- Table reports (summary line)
