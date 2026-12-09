"""TraceWeaver: local-first trace analysis for AI-agent systems."""

from .models import Span
from .storage import DuplicateSpanConflict, TraceStore

__version__ = "1.0.0"

__all__ = ["DuplicateSpanConflict", "Span", "TraceStore", "__version__"]
