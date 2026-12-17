"""EEG session quality-control tools."""

from .core import ChannelStats, SessionReport, analyze_csv

__all__ = ["ChannelStats", "SessionReport", "analyze_csv"]
__version__ = "0.1.0"
