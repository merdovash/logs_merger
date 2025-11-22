"""
Generate an HTML waterfall visualization of the timeline report.
"""
from pathlib import Path
from timeline_report import build_combined_report, WaterfallChart

def main():
    """Generate HTML waterfall report and save to file."""
    
    # Check if data files exist
    data_dir = Path("./3")
    har_file = data_dir / "ui.har"
    backend_file = data_dir / "backend.csv"
    react_file = data_dir / "react.json"
    
    if not har_file.exists():
        print(f"Error: HAR file not found at {har_file}")
        return
    
    if not backend_file.exists():
        print(f"Error: Backend file not found at {backend_file}")
        return
    
    print("Generating waterfall timeline report...")
    print(f"  HAR: {har_file}")
    print(f"  Backend: {backend_file}")
    print(f"  React: {react_file if react_file.exists() else 'Not found (optional)'}")
    
    # Build the combined report
    report = build_combined_report(
        str(har_file),
        str(backend_file),
        react_file=str(react_file) if react_file.exists() else None,
        idle_gap_ms=20000,
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    
    # Create waterfall chart using the new API
    chart = WaterfallChart(report, title="Timeline Waterfall Report")
    output_file = chart.save("timeline_waterfall.html")
    
    print(f"\n[SUCCESS] Waterfall chart saved to: {output_file}")
    print("[INFO] Open this file in your browser to view the interactive timeline!")

if __name__ == "__main__":
    main()
