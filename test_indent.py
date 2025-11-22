
from datetime import datetime
from timeline_report.domain import TimelineEvent, ExecutionReport
from timeline_report.formatter import _format_table, _format_markdown
from pathlib import Path

def test_refactoring():
    """Test that the unified event column is correctly formatted in table and markdown outputs."""
    event = TimelineEvent(
        sequence=1,
        started_at=datetime.now(),
        since_start_ms=0,
        duration_ms=10,
        method="POST",
        url="http://example.com",
        status=200,
        status_text="OK",
        page_ref=None,
        page_title=None,
        mime_type="application/json",
        transfer_bytes=100,
        body_method="UiMethod",
        bundle_name=None,
        source="ui",
        metadata={"phase": "start"}
    )
    
    report = ExecutionReport(
        source=Path("test.har"),
        generated_at=datetime.now(),
        duration_ms=10,
        pages={},
        events=[event]
    )
    
    table_output = _format_table(report)
    markdown_output = _format_markdown(report)
    
    print("Table Output:")
    print(table_output)
    print("\nMarkdown Output:")
    print(markdown_output)
    
    if "[ui][start]UiMethod" in table_output and "[ui][start]UiMethod" in markdown_output:
        print("\nSUCCESS: Both formats contain the unified event column.")
    else:
        print("\nFAILURE: Unified event column missing or incorrect.")

if __name__ == "__main__":
    test_refactoring()
