"""Generate waterfall with auto-calculated offsets for testing."""
from pathlib import Path
from timeline_report import build_combined_report, create_waterfall_chart, FolderFileProvider
from timeline_report.offset import BackendOffsetCalculator, ReactOffsetCalculator

folder = Path("3")
if folder.exists():
    provider = FolderFileProvider(folder)
    
    # Build report without auto-offset to check original state
    from timeline_report.report import merge_reports
    from timeline_report.backend import build_backend_report
    from timeline_report.parser import build_execution_report
    from timeline_report.react import build_react_report
    from timeline_report.domain import MAX_IDLE_GAP_MS
    
    har_report = build_execution_report(provider.har_file, idle_gap_ms=MAX_IDLE_GAP_MS)
    backend_report = build_backend_report(provider.backend_file, idle_gap_ms=MAX_IDLE_GAP_MS, 
                                          allowed_methods=None, offset_ms=0.0)
    react_report = None
    if provider.react_file:
        base_time = har_report.events[0].started_at if har_report.events else None
        if base_time:
            react_report = build_react_report(provider.react_file, base_time=base_time, 
                                             idle_gap_ms=MAX_IDLE_GAP_MS, offset_ms=0.0)
    
    reports = [har_report, backend_report]
    if react_report:
        reports.append(react_report)
    
    merged = merge_reports(reports)
    
    # Calculate offsets
    backend_calc = BackendOffsetCalculator()
    react_calc = ReactOffsetCalculator()
    
    backend_offset = backend_calc.calculate_offset(merged.events)
    react_offset = react_calc.calculate_offset(merged.events) if react_report else 0.0
    
    print(f"Calculated backend_offset: {backend_offset:.2f} ms")
    print(f"Calculated react_offset: {react_offset:.2f} ms")
    
    # Now build with auto-offset
    report = build_combined_report(provider)
    
    print(f"\nGenerated report with {len(report.events)} events")
    print("Creating waterfall chart...")
    
    create_waterfall_chart(report, "test_auto_offset.html", title="Auto-Offset Test")
    
    print("Chart created: test_auto_offset.html")
    print("Open it in your browser to verify backend alignment.")
else:
    print(f"Folder {folder} not found")
