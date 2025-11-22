"""
Examples demonstrating the Waterfall Chart API.

This module shows various ways to use the WaterfallChart API to create
interactive timeline visualizations.
"""
from pathlib import Path
from timeline_report import (
    build_combined_report,
    WaterfallChart,
    create_waterfall_chart,
)


def example_1_basic():
    """Example 1: Basic usage with default settings."""
    print("Example 1: Basic waterfall chart")
    
    # Build the report
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        react_file="./3/react.json",
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    
    # Create and save chart with defaults
    output = create_waterfall_chart(report, "example1_basic.html")
    print(f"  Saved to: {output}")


def example_2_custom_colors():
    """Example 2: Customize colors."""
    print("\nExample 2: Custom color scheme")
    
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        react_file="./3/react.json",
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    
    # Use convenience function with custom colors
    output = create_waterfall_chart(
        report,
        "example2_colors.html",
        title="Custom Colors Timeline",
        ui="#1e88e5",         # Material Blue
        backend="#e53935",    # Material Red
        react="#43a047",      # Material Green
    )
    print(f"  Saved to: {output}")


def example_3_fluent_api():
    """Example 3: Using the fluent API for advanced customization."""
    print("\nExample 3: Fluent API with chaining")
    
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        react_file="./3/react.json",
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    
    # Use fluent API for full control
    chart = WaterfallChart(report, title="Advanced Timeline Chart")
    output = (chart
        .set_colors(
            ui="#0288d1",
            backend="#d32f2f",
            react="#388e3c"
        )
        .set_height(800)  # Custom height
        .save("example3_fluent.html"))
    
    print(f"  Saved to: {output}")


def example_4_minimal():
    """Example 4: Minimal chart without legend and stats."""
    print("\nExample 4: Minimal chart")
    
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        backend_offset_ms=-1380.0,
    )
    
    # Create minimal chart
    chart = WaterfallChart(report, title="Minimal Timeline")
    output = (chart
        .hide_legend()
        .hide_stats()
        .save("example4_minimal.html"))
    
    print(f"  Saved to: {output}")


def example_5_limited_events():
    """Example 5: Show only first N events."""
    print("\nExample 5: Limited to 50 events")
    
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        react_file="./3/react.json",
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    
    # Limit to first 50 events
    output = create_waterfall_chart(
        report,
        "example5_limited.html",
        title="First 50 Events",
        limit=50
    )
    print(f"  Saved to: {output}")


def example_6_html_string():
    """Example 6: Get HTML as string instead of saving."""
    print("\nExample 6: HTML string output")
    
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        backend_offset_ms=-1380.0,
    )
    
    # Get HTML as string (no output_path)
    html_content = create_waterfall_chart(report, title="In-Memory Chart")
    
    print(f"  Generated HTML string: {len(html_content)} bytes")
    print(f"  First 100 chars: {html_content[:100]}...")
    
    # You could now send this HTML via email, API, etc.
    # Or embed it in another page, etc.


def example_7_multiple_charts():
    """Example 7: Create multiple charts with different configurations."""
    print("\nExample 7: Multiple charts from same data")
    
    # Build report once
    report = build_combined_report(
        "./3/ui.har",
        "./3/backend.csv",
        react_file="./3/react.json",
        backend_offset_ms=-1380.0,
        react_offset_ms=36578.0
    )
    
    # Create multiple variations
    configs = [
        ("example7_full.html", "Complete Timeline", None),
        ("example7_first100.html", "First 100 Events", 100),
        ("example7_first50.html", "First 50 Events", 50),
    ]
    
    for filename, title, limit in configs:
        chart = WaterfallChart(report, title=title, limit=limit)
        output = chart.save(filename)
        print(f"  Saved: {output}")


def run_all_examples():
    """Run all examples."""
    print("="*60)
    print("WATERFALL CHART API EXAMPLES")
    print("="*60)
    
    # Check if data exists
    data_dir = Path("./3")
    if not data_dir.exists():
        print("\nError: Data directory './3' not found!")
        print("Please ensure you have the sample data files:")
        print("  - ./3/ui.har")
        print("  - ./3/backend.csv")
        print("  - ./3/react.json")
        return
    
    try:
        example_1_basic()
        example_2_custom_colors()
        example_3_fluent_api()
        example_4_minimal()
        example_5_limited_events()
        example_6_html_string()
        example_7_multiple_charts()
        
        print("\n" + "="*60)
        print("All examples completed successfully!")
        print("="*60)
        
    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_examples()
