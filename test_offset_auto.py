"""Test script for offset auto-calculation."""
from pathlib import Path
from timeline_report.files import FolderFileProvider
from timeline_report.report import build_combined_report, format_report

# Test with folder "3" (which contains HAR, backend CSV, and React JSON)
folder = Path("3")

if folder.exists():
    provider = FolderFileProvider(folder)
    
    print("Building combined report with auto-calculated offsets...")
    report = build_combined_report(provider)
    
    print(f"\nReport statistics:")
    print(f"  Total events: {len(report.events)}")
    print(f"  Duration: {report.duration_ms:.2f} ms")
    print(f"  Worker time: {report.total_worker_time_ms:.2f} ms")
    print(f"  Overhead: {report.total_overhead_ms:.2f} ms")
    print(f"  Rerender time: {report.total_rerender_time_ms:.2f} ms")
    
    print("\nFirst 10 events:")
    formatted = format_report(report, "table", limit=10)
    print(formatted)
else:
    print(f"Folder '{folder}' not found. Please provide a valid folder path.")
