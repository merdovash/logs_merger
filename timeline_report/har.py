from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, Optional

# Re-export for backward compatibility
from .domain import MAX_IDLE_GAP_MS, ExecutionReport, TimelineEvent
from .formatter import format_report
from .parser import HarParsingError, HarTimelineBuilder, build_execution_report


def render_execution_report(
    har_file: Path | str,
    output_format: str = "table",
    limit: Optional[int] = None,
    idle_gap_ms: float = MAX_IDLE_GAP_MS,
    max_duration_ms: Optional[float] = None,
) -> str:
    """
    Build an ExecutionReport from HAR and render it to a string.

    Parameters
    ----------
    har_file:
        Path to a HAR capture (str or Path).
    output_format:
        One of ``table``, ``markdown``, ``json``.
    limit:
        Optional limit for textual formats.
    """

    report = build_execution_report(
        har_file,
        idle_gap_ms=idle_gap_ms,
        max_duration_ms=max_duration_ms,
    )
    return format_report(report, output_format, limit)


def main(argv: Optional[Iterable[str]] = None) -> int:
    """Main entry point for the HAR report generator."""
    parser = argparse.ArgumentParser(
        description="Build a chronological execution report from a HAR network capture.",
    )
    parser.add_argument("har_file", type=Path, help="Path to the HAR file to parse")
    parser.add_argument(
        "-f",
        "--format",
        choices=("table", "markdown", "json"),
        default="table",
        help="Output format (default: table)",
    )
    parser.add_argument(
        "-l",
        "--limit",
        type=int,
        default=None,
        help="Limit number of timeline events in the textual/markdown output",
    )
    parser.add_argument(
        "--idle-gap",
        type=float,
        default=MAX_IDLE_GAP_MS,
        help=f"Stop the timeline when there is no activity for this many milliseconds (default: {int(MAX_IDLE_GAP_MS)})",
    )
    parser.add_argument(
        "--max-duration",
        type=float,
        default=None,
        help="Limit the considered execution window to N milliseconds (optional)",
    )

    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        builder = HarTimelineBuilder(
            args.har_file,
            idle_gap_ms=args.idle_gap,
            max_duration_ms=args.max_duration,
        )
        report = builder.build()
    except HarParsingError as exc:
        print(f"Failed to build report: {exc}")
        return 1

    print(format_report(report, args.format, args.limit))
    return 0


if __name__ == "__main__":
    # Example usage
    print(render_execution_report("fix-online.sbis.ru-04.10.23.har", "markdown", 100))
