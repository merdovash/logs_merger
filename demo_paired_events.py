"""
Demo comparing individual events vs paired events visualization.
"""
from timeline_report import build_combined_report, WaterfallChart

print("="*80)
print("WATERFALL CHART - PAIRED EVENTS DEMO")
print("="*80)

# Build report
print("\nBuilding combined report...")
report = build_combined_report(
    "./3/ui.har",
    "./3/backend.csv",
    react_file="./3/react.json",
    backend_offset_ms=-1380.0,
    react_offset_ms=36578.0
)

print(f"Total events in report: {len(report.events)}")

# Show what pairs are created
chart = WaterfallChart(report)
pairs = chart._group_into_pairs(report.events)

print(f"\nTotal pairs created: {len(pairs)}")
print("\nBreakdown by type:")
from collections import Counter
pair_types = Counter(p["type"] for p in pairs)
for pair_type, count in pair_types.items():
    print(f"  {pair_type:20s}: {count:3d} bars")

# Generate the paired waterfall chart
print("\nGenerating paired waterfall chart...")
path = chart.save("timeline_waterfall_paired.html")
print(f"[OK] Saved to: {path}")

print("\n" + "="*80)
print("VISUALIZATION METRICS")
print("="*80)
print(f"Original events:        {len(report.events):4d}")
print(f"Paired bars:            {len(pairs):4d}")
print(f"Reduction:              {(1 - len(pairs)/len(report.events))*100:.1f}%")
print(f"Events per bar (avg):   {len(report.events)/len(pairs):.1f}")

print("\n" + "="*80)
print("EXAMPLE COMPARISON")
print("="*80)

# Show first UI pair
ui_pair = next((p for p in pairs if p["type"] == "ui"), None)
if ui_pair:
    start = ui_pair["start"]
    end = ui_pair["end"]
    duration = end.since_start_ms - start.since_start_ms
    print("\nUI Request Example:")
    print(f"  Method: {start.body_method}")
    print(f"  OLD approach would show:")
    print(f"    - Event 1: [ui][start] at {start.since_start_ms:.1f}ms")
    print(f"    - Event 2: [ui][finish] at {end.since_start_ms:.1f}ms")
    print(f"  NEW approach shows:")
    print(f"    - Single bar from {start.since_start_ms:.1f}ms to {end.since_start_ms:.1f}ms")
    print(f"    - Duration: {duration:.1f}ms")

# Show first backend pair
backend_pair = next((p for p in pairs if p["type"] == "backend_exec"), None)
if backend_pair:
    start = backend_pair["start"]
    end = backend_pair["end"]
    duration = end.since_start_ms - start.since_start_ms
    print("\nBackend Execution Example:")
    print(f"  Method: {start.body_method}")
    print(f"  OLD approach would show:")
    print(f"    - Event 1: [bl][start] at {start.since_start_ms:.1f}ms")
    print(f"    - Event 2: [bl][finish] at {end.since_start_ms:.1f}ms")
    print(f"  NEW approach shows:")
    print(f"    - Single bar from {start.since_start_ms:.1f}ms to {end.since_start_ms:.1f}ms")
    print(f"    - Duration: {duration:.1f}ms (actual worker time)")

print("\n" + "="*80)
print("[SUCCESS] Open timeline_waterfall_paired.html in your browser!")
print("="*80)
