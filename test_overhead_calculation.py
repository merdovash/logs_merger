"""
Test script to verify overhead calculation includes [bl][return] → [ui][finish] timing.
"""
from timeline_report import build_combined_report

def main():
    """
    Build a report and show overhead breakdown.
    """
    print("=" * 70)
    print("OVERHEAD CALCULATION VERIFICATION")
    print("=" * 70)
    print()
    
    # Build report with React events
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        react_file="./3/react.json",
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    
    print(f"Source: {report.source}")
    print(f"Total events: {len(report.events)}")
    print()
    
    print("METRICS:")
    print(f"  Total duration:       {report.duration_ms:>10,.0f} ms")
    print(f"  Total worker time:    {report.total_worker_time_ms:>10,.0f} ms")
    print(f"  Total overhead:       {report.total_overhead_ms:>10,.0f} ms  &lt;- NOW INCLUDES [bl][return]->[ui][finish]")
    print(f"  Total rerender time:  {report.total_rerender_time_ms:>10,.0f} ms")
    print()
    
    # Show examples of events that contribute to overhead
    print("OVERHEAD COMPONENTS:")
    print()
    
    ui_delay_count = 0
    queue_wait_count = 0
    total_ui_delay = 0.0
    total_queue_wait = 0.0
    
    for event in report.events:
        if event.metadata.get("ui_delay_ms"):
            ui_delay_count += 1
            total_ui_delay += event.metadata["ui_delay_ms"]
        
        if event.metadata.get("queue_wait_ms"):
            queue_wait_count += 1
            total_queue_wait += event.metadata["queue_wait_ms"]
    
    print("  1. Network delay ([ui][start] -> [bl][queue]):")
    print(f"     Count: {ui_delay_count}, Total: {total_ui_delay:.0f} ms")
    print()
    
    print("  2. Queue wait ([bl][queue] -> [bl][start]):")
    print(f"     Count: {queue_wait_count}, Total: {total_queue_wait:.0f} ms")
    print()
    
    # Calculate response overhead (the remaining overhead)
    response_overhead = report.total_overhead_ms - total_ui_delay - total_queue_wait
    print("  3. Response time (backend completion -> UI finish):")
    print("     Includes both:")
    print("       - [bl][finish] -> [ui][finish] (worker operations)")
    print("       - [bl][return] -> [ui][finish] (queue operations) <- NEW!")
    print(f"     Total: {response_overhead:.0f} ms")
    print()
    
    print("=" * 70)
    print("Example events showing [bl][return] -> [ui][finish]:")
    print("=" * 70)
    
    # Find examples of queue operations (with [bl][return])
    bl_returns = {}
    ui_finishes = {}
    
    for event in report.events[:100]:  # Check first 100 events
        phase = event.metadata.get("phase", "")
        
        if event.source == "backend" and phase == "return":
            bl_returns[event.body_method] = event
        elif event.source == "ui" and event.status_text == "finish":
            ui_finishes[event.body_method] = event
    
    # Match them up
    examples = 0
    for method, bl_return in bl_returns.items():
        if method in ui_finishes:
            ui_finish = ui_finishes[method]
            response_time = (ui_finish.started_at - bl_return.started_at).total_seconds() * 1000.0
            
            if response_time > 0:
                print(f"\nMethod: {method}")
                print(f"  [bl][return] at: {bl_return.since_start_ms:.0f} ms")
                print(f"  [ui][finish] at: {ui_finish.since_start_ms:.0f} ms")
                print(f"  Response overhead: {response_time:.0f} ms <- This is now counted!")
                
                examples += 1
                if examples >= 3:
                    break
    
    print()
    print("=" * 70)

if __name__ == "__main__":
    main()
