"""Analysis orchestration service."""

from __future__ import annotations

from app.models.analysis import AnalysisReport
from app.models.roster_file import RosterFile
from app.parser.analyzer import RosterAnalyzer


class AnalysisService:
    def __init__(self, analyzer: RosterAnalyzer | None = None) -> None:
        self.analyzer = analyzer or RosterAnalyzer()

    def analyze(self, roster: RosterFile) -> AnalysisReport:
        report = self.analyzer.analyze(roster.data, path=roster.path)
        roster.analysis = report
        return report
