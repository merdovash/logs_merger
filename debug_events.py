"""
Debug script to inspect event phases and sources.
"""
from timeline_report import build_combined_report
from collections import defaultdict

# Build report
report = build_combined_report(
    "./3/ui.har",
    "./3/backend.csv",
    react_file="./3/react.json",
    backend_offset_ms=-1380.0,
    react_offset_ms=36578.0
)

print("="*80)
print(f"TOTAL EVENTS: {len(report.events)}")
print("="*80)

# Group by source and phase
by_source = defaultdict(lambda: defaultdict(int))
for event in report.events:
    source = event.source
    phase = event.metadata.get("phase", "NO_PHASE")
    by_source[source][phase] += 1

print("\nEvents by Source and Phase:")
print("-"*80)
for source in sorted(by_source.keys()):
    print(f"\n{source.upper()}:")
    for phase in sorted(by_source[source].keys()):
        count = by_source[source][phase]
        print(f"  {phase:15s}: {count:4d}")

# Show some sample UI events  
print("\n" + "="*80)
print("SAMPLE UI EVENTS:")
print("="*80)
ui_events = [e for e in report.events if e.source == "ui"][:10]
for idx, event in enumerate(ui_events, 1):
    phase = event.metadata.get("phase", "NO_PHASE")
    method = event.body_method or "N/A"
    print(f"{idx}. [{phase:10s}] {method} @ {event.since_start_ms:.1f}ms")

# Show some sample backend events
print("\n" + "="*80)
print("SAMPLE BACKEND EVENTS:")
print("="*80)
backend_events = [e for e in report.events if e.source == "backend"][:10]
for idx, event in enumerate(backend_events, 1):
    phase = event.metadata.get("phase", "NO_PHASE")
    method = event.body_method or "N/A"
    req_uuid = event.metadata.get("request_uuid", "N/A")
    print(f"{idx}. [{phase:10s}] {method} @ {event.since_start_ms:.1f}ms (uuid: {req_uuid[:8] if req_uuid != 'N/A' else 'N/A'}...)")
