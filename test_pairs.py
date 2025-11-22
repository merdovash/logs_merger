"""
Test script to show which event pairs are being created in the waterfall chart.
"""
from timeline_report import build_combined_report
from timeline_report.waterfall import WaterfallChart

# Build report
report = build_combined_report(
    "./3/ui.har",
    "./3/backend.csv",
    react_file="./3/react.json",
    backend_offset_ms=-1380.0,
    react_offset_ms=36578.0
)

# Create chart instance to access the pairing logic
chart = WaterfallChart(report, title="Event Pairs Test")
pairs = chart._group_into_pairs(report.events)

print("="*80)
print(f"TOTAL PAIRS CREATED: {len(pairs)}")
print("="*80)

# Group by type
pairs_by_type = {}
for pair in pairs:
    pair_type = pair["type"]
    if pair_type not in pairs_by_type:
        pairs_by_type[pair_type] = []
    pairs_by_type[pair_type].append(pair)

# Show summary
print("\nSummary by Type:")
print("-"*80)
for pair_type, type_pairs in pairs_by_type.items():
    print(f"{pair_type:20s}: {len(type_pairs):4d} pairs")

# Show some examples
print("\n" + "="*80)
print("SAMPLE PAIRS (First 5 of each type)")
print("="*80)

for pair_type, type_pairs in pairs_by_type.items():
    print(f"\n{pair_type.upper()} Pairs:")
    print("-"*80)
    for idx, pair in enumerate(type_pairs[:5], 1):
        start = pair["start"]
        end = pair["end"]
        duration = end.since_start_ms - start.since_start_ms
        method = start.body_method or start.url or "N/A"
        if len(method) > 50:
            method = method[:47] + "..."
        
        print(f"{idx}. {method}")
        print(f"   Start: {start.since_start_ms:.1f}ms ({start.metadata.get('phase', 'N/A')})")
        print(f"   End:   {end.since_start_ms:.1f}ms ({end.metadata.get('phase', 'N/A')})")
        print(f"   Duration: {duration:.1f}ms")

print("\n" + "="*80)
