"""
League SDK - Python library for MCP Even/Odd League
"""

from .config_models import (
    NetworkConfig,
    SecurityConfig,
    TimeoutsConfig,
    RetryPolicyConfig,
    SystemConfig,
    RefereeConfig,
    PlayerConfig,
    LeagueManagerConfig,
    AgentsConfig,
    ScoringConfig,
    ScheduleConfig,
    ParticipantsConfig,
    LeagueConfig,
    GameConfig,
    GamesRegistry,
    # Data models
    PlayerStanding,
    MatchResult,
    RoundInfo,
    # Protocol constants per CONTRACTS.md
    ProtocolVersion,
    MessageTypes,
    ErrorCodes,
    GameResultStatus,
    RegistrationStatus,
    LeagueStatus,
)

from .config_loader import ConfigLoader
from .repositories import (
    StandingsRepository,
    RoundsRepository,
    MatchRepository,
    PlayerHistoryRepository,
)
from .logger import JsonLogger

__all__ = [
    # Config Models
    "NetworkConfig",
    "SecurityConfig",
    "TimeoutsConfig",
    "RetryPolicyConfig",
    "SystemConfig",
    "RefereeConfig",
    "PlayerConfig",
    "LeagueManagerConfig",
    "AgentsConfig",
    "ScoringConfig",
    "ScheduleConfig",
    "ParticipantsConfig",
    "LeagueConfig",
    "GameConfig",
    "GamesRegistry",
    # Data Models
    "PlayerStanding",
    "MatchResult",
    "RoundInfo",
    # Protocol Constants (per CONTRACTS.md)
    "ProtocolVersion",
    "MessageTypes",
    "ErrorCodes",
    "GameResultStatus",
    "RegistrationStatus",
    "LeagueStatus",
    # Config Loader
    "ConfigLoader",
    # Repositories
    "StandingsRepository",
    "RoundsRepository",
    "MatchRepository",
    "PlayerHistoryRepository",
    # Logger
    "JsonLogger",
]
