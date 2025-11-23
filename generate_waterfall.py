"""
Generate an HTML waterfall visualization of the timeline report.
"""
from pathlib import Path
from timeline_report import build_combined_report, WaterfallChart

def main():
    """Generate HTML waterfall report and save to file."""
    
    import argparse

    parser = argparse.ArgumentParser(description="Generate HTML waterfall visualization.")
    parser.add_argument("--folder", type=Path, default=Path("./3"), help="Folder containing data files (default: ./3)")
    parser.add_argument("--har", type=Path, help="Path to HAR file (overrides folder)")
    parser.add_argument("--backend", type=Path, help="Path to backend CSV file (overrides folder)")
    parser.add_argument("--react", type=Path, help="Path to React JSON file (overrides folder)")
    
    args = parser.parse_args()
    
    from timeline_report import FolderFileProvider, ExplicitFileProvider

    # Determine file provider
    if args.har or args.backend or args.react:
        # Use explicit paths if any are provided (others might be None, handled by provider or error later)
        # However, ExplicitFileProvider expects paths.
        # If the user mixes --folder and --har, we should probably prioritize --har but use folder for others?
        # The previous logic was: if arg provided use it, else look in folder.
        # Let's construct explicit paths resolving against folder if needed.
        
        def resolve(path_arg, folder, ext):
            if path_arg:
                return path_arg
            # If not provided, try to find in folder
            files = list(folder.glob(f"*{ext}"))
            return files[0] if files else None

        har = resolve(args.har, args.folder, ".har")
        backend = resolve(args.backend, args.folder, ".csv")
        react = resolve(args.react, args.folder, ".json")
        
        if not har:
             print(f"Error: No .har file found (checked args and {args.folder})")
             return
        if not backend:
             print(f"Error: No .csv file found (checked args and {args.folder})")
             return

        provider = ExplicitFileProvider(har, backend, react)
    else:
        # Pure folder mode
        try:
            provider = FolderFileProvider(args.folder)
        except FileNotFoundError as e:
            print(f"Error: {e}")
            return

    print("Generating waterfall timeline report...")
    print(f"  HAR: {provider.har_file}")
    print(f"  Backend: {provider.backend_file}")
    print(f"  React: {provider.react_file if provider.react_file else 'Not found (optional)'}")
    
    # Build the combined report
    report = build_combined_report(
        provider,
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
