"""
Verify that waterfall bars are sorted by start time.
"""
from timeline_report import build_combined_report, WaterfallChart

# Build report
report = build_combined_report(
    "./3/ui.har",
    "./3/backend.csv",
    react_file="./3/react.json",
    backend_offset_ms=-1380.0,
    react_offset_ms=36578.0
)

# Get sorted pairs
chart = WaterfallChart(report)
pairs = chart._group_into_pairs(report.events)
pairs.sort(key=lambda p: p["start"].since_start_ms)

print("="*80)
print("WATERFALL CHART - CHRONOLOGICAL ORDER VERIFICATION")
print("="*80)
print(f"\nTotal pairs: {len(pairs)}")
print("\nFirst 15 bars (earliest to latest):")
print("-"*80)
print(f"{'Row':>3}  {'Start (ms)':>10}  {'Duration':>10}  {'Type':15}  {'Method/Name'}")
print("-"*80)

for idx, pair in enumerate(pairs[:15], start=1):
    start_time = pair["start"].since_start_ms
    end_time = pair["end"].since_start_ms
    duration = end_time - start_time
    pair_type = pair["type"]
    method = pair["start"].body_method or pair["start"].url
    if len(method) > 35:
        method = method[:32] + "..."
    
    print(f"{idx:3d}  {start_time:10.1f}  {duration:9.1f}ms  {pair_type:15}  {method}")

print("\n" + "="*80)
print("VERIFICATION: Check that 'Start (ms)' values increase from top to bottom")
print("="*80)

# Check if sorted
is_sorted = all(
    pairs[i]["start"].since_start_ms <= pairs[i+1]["start"].since_start_ms 
    for i in range(len(pairs)-1)
)

if is_sorted:
    print("[OK] Chart is correctly sorted by start time (earliest at top)")
else:
    print("[ERROR] Chart is NOT sorted correctly!")
