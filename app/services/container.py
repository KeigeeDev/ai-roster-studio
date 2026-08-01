"""Dependency injection container for application services."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.ai.registry import AIProviderRegistry
from app.marketplace.service import MarketplaceService
from app.parser.analyzer import RosterAnalyzer
from app.plugins.manager import PluginManager
from app.services.ai_edit_service import AIEditService
from app.services.analysis_service import AnalysisService
from app.services.annotation_service import AnnotationService
from app.services.diff_service import DiffService
from app.services.edit_service import EditService
from app.services.finding_pack_service import FindingPackService
from app.services.player_service import PlayerService
from app.services.report_service import ReportService
from app.services.roster_service import RosterService
from app.services.signature_service import SignatureService


@dataclass
class ServiceContainer:
    """Composition root — wires parser, services, AI, plugins, marketplace."""

    analyzer: RosterAnalyzer = field(default_factory=RosterAnalyzer)
    roster_service: RosterService = field(init=False)
    analysis_service: AnalysisService = field(init=False)
    player_service: PlayerService = field(default_factory=PlayerService)
    edit_service: EditService = field(init=False)
    ai_edit_service: AIEditService = field(init=False)
    marketplace_service: MarketplaceService = field(init=False)
    diff_service: DiffService = field(default_factory=DiffService)
    annotation_service: AnnotationService = field(default_factory=AnnotationService)
    signature_service: SignatureService = field(default_factory=SignatureService)
    finding_pack_service: FindingPackService = field(default_factory=FindingPackService)
    report_service: ReportService = field(default_factory=ReportService)
    ai_registry: AIProviderRegistry = field(default_factory=AIProviderRegistry)
    plugin_manager: PluginManager = field(default_factory=PluginManager)

    def __post_init__(self) -> None:
        self.roster_service = RosterService()
        self.analysis_service = AnalysisService(self.analyzer)
        self.edit_service = EditService(self.player_service)
        self.ai_registry.register_defaults()
        self.ai_edit_service = AIEditService(
            self.ai_registry,
            self.edit_service,
            self.player_service,
        )
        self.marketplace_service = MarketplaceService(self.plugin_manager)
