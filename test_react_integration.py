
from pathlib import Path
from timeline_report.report import render_combined_report

def test_react_integration():
    """Test the integration of React events into the combined report."""
    base_dir = Path("d:/har/parser/src/3")
    har_file = base_dir / "ui.har"
    backend_file = base_dir / "backend.csv"
    react_file = base_dir / "react.json"
    
    print("Generating report...")
    report = render_combined_report(
        har_file,
        backend_file,
        react_file=react_file,
        output_format="table",
        limit=200
    )
    
    # Count events by source
    from timeline_report.report import build_combined_report
    raw_report = build_combined_report(har_file, backend_file, react_file=react_file)
    counts = {}
    for event in raw_report.events:
        counts[event.source] = counts.get(event.source, 0) + 1
    print("Event counts:", counts)
    
    print(report[:2000]) # Print first 2000 chars

if __name__ == "__main__":
    test_react_integration()
