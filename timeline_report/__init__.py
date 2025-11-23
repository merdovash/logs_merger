"""
Utilities for building timeline reports from heterogeneous log sources.

At the moment only Chrome HAR parsing is implemented. Additional log
sources (server, mobile, etc.) can plug into the same report pipeline in
future steps.
"""

from .domain import (  # noqa: F401
    ExecutionReport,
    MAX_IDLE_GAP_MS,
    TimelineEvent,
)
from .parser import (  # noqa: F401
    HarTimelineBuilder,
    build_execution_report,
)
from .backend import (  # noqa: F401
    BackendTimelineBuilder,
    build_backend_report,
    render_backend_report,
)
from .report import (  # noqa: F401
    build_combined_report,
    render_combined_report,
    merge_reports,
)
from .waterfall import (  # noqa: F401
    WaterfallChart,
    create_waterfall_chart,
)
from .files import (  # noqa: F401
    FileProvider,
    FolderFileProvider,
    ExplicitFileProvider,
)

