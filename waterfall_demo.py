"""
Quick demo of the Waterfall Chart API.

This script demonstrates the most common use cases in a simple, 
copy-paste friendly format.
"""
from pathlib import Path
from timeline_report import build_combined_report, WaterfallChart, create_waterfall_chart, ExplicitFileProvider

def demo_1_simplest():
    """Simplest possible usage - 2 lines of code."""
    print("Demo 1: Simplest usage (2 lines)")
    provider = ExplicitFileProvider("./3/ui.har", "./3/backend.csv")
    report = build_combined_report(provider)
    create_waterfall_chart(report, "demo1_simple.html")
    print("  [OK] Created demo1_simple.html\n")


def demo_2_with_react():
    """Add React events."""
    print("Demo 2: With React events")
    provider = ExplicitFileProvider("./3/ui.har", "./3/backend.csv", "./3/react.json")
    report = build_combined_report(
        provider,
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    create_waterfall_chart(report, "demo2_react.html")
    print("  [OK] Created demo2_react.html\n")


def demo_3_custom_colors():
    """Customize the colors."""
    print("Demo 3: Custom colors")
    provider = ExplicitFileProvider("./3/ui.har", "./3/backend.csv")
    report = build_combined_report(provider)
    create_waterfall_chart(
        report,
        "demo3_colors.html",
        ui="#1e88e5",      # Material Blue
        backend="#e53935",  # Material Red
    )
    print("  [OK] Created demo3_colors.html with custom colors\n")


def demo_4_fluent_api():
    """Use the fluent API for more control."""
    print("Demo 4: Fluent API")
    provider = ExplicitFileProvider("./3/ui.har", "./3/backend.csv")
    report = build_combined_report(provider)
    
    path = (WaterfallChart(report, title="Custom Timeline")
        .set_colors(ui="#0288d1", backend="#d32f2f")
        .set_height(800)
        .save("demo4_fluent.html"))
    
    print(f"  [OK] Created {path}\n")


def demo_5_get_html_string():
    """Get HTML as string instead of saving to file."""
    print("Demo 5: Get HTML string")
    provider = ExplicitFileProvider("./3/ui.har", "./3/backend.csv")
    report = build_combined_report(provider)
    
    # No output_path = returns HTML string
    html = create_waterfall_chart(report, title="String Output")
    
    print(f"  [OK] Generated HTML: {len(html):,} bytes")
    print(f"  [OK] First 80 chars: {html[:80]}...\n")


def demo_6_limited_events():
    """Show only first N events."""
    print("Demo 6: Limited events")
    provider = ExplicitFileProvider("./3/ui.har", "./3/backend.csv")
    report = build_combined_report(provider)
    create_waterfall_chart(report, "demo6_limited.html", limit=50)
    print("  [OK] Created demo6_limited.html (first 50 events only)\n")


def main():
    """Run all demos."""
    print("="*60)
    print("WATERFALL CHART API - QUICK DEMOS")
    print("="*60 + "\n")
    
    # Check if data exists
    if not Path("./3/ui.har").exists():
        print("[WARNING] Data files not found in ./3/")
        print("Please ensure you have:")
        print("  - ./3/ui.har")
        print("  - ./3/backend.csv")
        return
    
    try:
        demo_1_simplest()
        demo_2_with_react()
        demo_3_custom_colors()
        demo_4_fluent_api()
        demo_5_get_html_string()
        demo_6_limited_events()
        
        print("="*60)
        print("[SUCCESS] All demos completed!")
        print("="*60)
        print("\nGenerated files:")
        for f in Path(".").glob("demo*.html"):
            print(f"  - {f}")
        print("\nOpen any .html file in your browser to view the chart.")
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
