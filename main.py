"""
This script provides a command-line interface to generate a combined timeline report.

It parses command-line arguments for input files (HAR, backend CSV, React JSON),
output format, event limits, and time offsets, then renders the report.
"""
import argparse
from timeline_report import render_combined_report


def main():
    """
    Main entry point for generating the timeline report.
    
    Parses command line arguments and prints the rendered report to stdout.
    """
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Generate timeline report.")
    parser.add_argument("--folder", type=Path, default=Path("./3"), help="Folder containing data files (default: ./3)")
    parser.add_argument("--har", help="Path to HAR file (overrides folder)")
    parser.add_argument("--backend", help="Path to backend CSV file (overrides folder)")
    parser.add_argument("--react", help="Path to React JSON file (overrides folder)")
    parser.add_argument("--format", default="markdown", choices=["table", "markdown", "json", "html"], help="Output format")
    parser.add_argument("--limit", type=int, default=100, help="Limit number of events")
    parser.add_argument("--idle-gap", type=float, default=20000, help="Idle gap in ms")
    parser.add_argument("--backend-offset", type=float, default=-1380.0, help="Backend offset in ms")
    parser.add_argument("--react-offset", type=float, default=36578.0, help="React offset in ms")

    args = parser.parse_args()

    from timeline_report import FolderFileProvider, ExplicitFileProvider

    # Determine file provider
    if args.har or args.backend or args.react:
        def resolve(path_arg, folder, ext):
            if path_arg:
                return path_arg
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
        try:
            provider = FolderFileProvider(args.folder)
        except FileNotFoundError as e:
            print(f"Error: {e}")
            return

    print(render_combined_report(
        provider,
        output_format=args.format,
        limit=args.limit,
        idle_gap_ms=args.idle_gap,
        backend_offset_ms=args.backend_offset,
        react_offset_ms=args.react_offset
    ))

if __name__ == "__main__":
    main()
