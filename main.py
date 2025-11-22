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
    parser = argparse.ArgumentParser(description="Generate timeline report.")
    parser.add_argument("--har", default="./3/ui.har", help="Path to HAR file")
    parser.add_argument("--backend", default="./3/backend.csv", help="Path to backend CSV file")
    parser.add_argument("--react", default="./3/react.json", help="Path to React JSON file")
    parser.add_argument("--format", default="markdown", choices=["table", "markdown", "json", "html"], help="Output format")
    parser.add_argument("--limit", type=int, default=100, help="Limit number of events")
    parser.add_argument("--idle-gap", type=float, default=20000, help="Idle gap in ms")
    parser.add_argument("--backend-offset", type=float, default=-1380.0, help="Backend offset in ms")
    parser.add_argument("--react-offset", type=float, default=36578.0, help="React offset in ms")

    args = parser.parse_args()

    print(render_combined_report(
        args.har,
        args.backend,
        react_file=args.react,
        output_format=args.format,
        limit=args.limit,
        idle_gap_ms=args.idle_gap,
        backend_offset_ms=args.backend_offset,
        react_offset_ms=args.react_offset
    ))

if __name__ == "__main__":
    main()
