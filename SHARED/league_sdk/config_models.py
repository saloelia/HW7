"""
Dataclass definitions for configuration models.
All models correspond to JSON configuration files.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class NetworkConfig:
    """Network configuration settings."""
    base_host: str = "localhost"
    default_league_manager_port: int = 8000
    default_referee_port_range: List[int] = field(default_factory=lambda: [8001, 8099])
    default_player_port_range: List[int] = field(default_factory=lambda: [8100, 8199])


@dataclass
class SecurityConfig:
    """Security configuration settings."""
    enable_auth_tokens: bool = True
    token_length: int = 32
    token_ttl_hours: int = 24


@dataclass
class TimeoutsConfig:
    """
    Timeout configuration settings.

    Per CONTRACTS.md Response Timeouts:
    - GAME_JOIN_ACK: 5s - Player forfeits if exceeded
    - CHOOSE_PARITY_RESPONSE: 30s - Technical loss if exceeded
    - Registration: 10s - Registration fails if exceeded
    - Default: 10s - Retry or error
    """
    register_referee_timeout_sec: int = 10
    register_player_timeout_sec: int = 10
    game_join_ack_timeout_sec: int = 5  # Per CONTRACTS.md
    move_timeout_sec: int = 30  # CHOOSE_PARITY_RESPONSE per CONTRACTS.md
    generic_response_timeout_sec: int = 10  # Default per CONTRACTS.md


@dataclass
class RetryPolicyConfig:
    """Retry policy configuration."""
    max_retries: int = 3
    backoff_strategy: str = "exponential"
    initial_delay_ms: int = 100
    max_delay_ms: int = 5000


@dataclass
class SystemConfig:
    """Global system configuration."""
    schema_version: str = "1.0.0"
    system_id: str = "league_system_prod"
    protocol_version: str = "league.v2"
    default_league_id: str = "league_2025_even_odd"
    network: NetworkConfig = field(default_factory=NetworkConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    timeouts: TimeoutsConfig = field(default_factory=TimeoutsConfig)
    retry_policy: RetryPolicyConfig = field(default_factory=RetryPolicyConfig)


@dataclass
class RefereeConfig:
    """Referee agent configuration."""
    referee_id: str = ""
    display_name: str = ""
    endpoint: str = ""
    version: str = "1.0.0"
    game_types: List[str] = field(default_factory=lambda: ["even_odd"])
    max_concurrent_matches: int = 2
    active: bool = True


@dataclass
class PlayerConfig:
    """Player agent configuration."""
    player_id: str = ""
    display_name: str = ""
    version: str = "1.0.0"
    preferred_leagues: List[str] = field(default_factory=list)
    game_types: List[str] = field(default_factory=lambda: ["even_odd"])
    default_endpoint: str = ""
    active: bool = True


@dataclass
class LeagueManagerConfig:
    """League manager configuration."""
    manager_id: str = "league_manager"
    display_name: str = "League Manager"
    endpoint: str = "http://localhost:8000/mcp"
    version: str = "1.0.0"


@dataclass
class AgentsConfig:
    """Registry of all agents."""
    schema_version: str = "1.0.0"
    league_manager: LeagueManagerConfig = field(default_factory=LeagueManagerConfig)
    referees: List[RefereeConfig] = field(default_factory=list)
    players: List[PlayerConfig] = field(default_factory=list)


@dataclass
class ScoringConfig:
    """Scoring configuration for a league."""
    win_points: int = 3
    draw_points: int = 1
    loss_points: int = 0
    technical_loss_points: int = 0
    tiebreakers: List[str] = field(default_factory=lambda: ["head_to_head", "wins", "goal_difference"])


@dataclass
class ScheduleConfig:
    """Schedule configuration for a league."""
    format: str = "round_robin"
    rounds_per_match: int = 1
    matches_per_round: int = 2


@dataclass
class ParticipantsConfig:
    """Participants configuration for a league."""
    min_players: int = 2
    max_players: int = 10000
    min_referees: int = 1
    max_referees: int = 100


@dataclass
class LeagueConfig:
    """League configuration."""
    schema_version: str = "1.0.0"
    league_id: str = ""
    display_name: str = ""
    game_type: str = "even_odd"
    status: str = "PENDING"
    scoring: ScoringConfig = field(default_factory=ScoringConfig)
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    participants: ParticipantsConfig = field(default_factory=ParticipantsConfig)


@dataclass
class GameConfig:
    """Game type configuration."""
    game_type: str = ""
    display_name: str = ""
    rules_module: str = ""
    max_round_time_sec: int = 60
    min_players: int = 2
    max_players: int = 2


@dataclass
class GamesRegistry:
    """Registry of supported game types."""
    schema_version: str = "1.0.0"
    games: List[GameConfig] = field(default_factory=list)


# Data models for runtime state

@dataclass
class PlayerStanding:
    """Standing for a single player."""
    rank: int = 0
    player_id: str = ""
    display_name: str = ""
    played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    points: int = 0


@dataclass
class MatchResult:
    """
    Result of a single match.

    Per CONTRACTS.md, status values can be:
    - "WIN": A player won the match
    - "DRAW": The match ended in a draw
    - "TECHNICAL_LOSS": A player lost due to timeout/error
    - "PENDING": Match not yet completed (internal use)
    """
    match_id: str = ""
    round_id: int = 0
    player_a_id: str = ""
    player_b_id: str = ""
    winner_id: Optional[str] = None
    winner_player_id: Optional[str] = None  # Alias per CONTRACTS.md
    drawn_number: int = 0
    number_parity: str = ""
    choices: Dict[str, str] = field(default_factory=dict)
    status: str = "PENDING"  # WIN, DRAW, TECHNICAL_LOSS, or PENDING
    reason: str = ""


@dataclass
class RoundInfo:
    """Information about a league round."""
    round_id: int = 0
    status: str = "PENDING"
    matches: List[Dict[str, Any]] = field(default_factory=list)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


# Protocol constants per CONTRACTS.md

class ProtocolVersion:
    """Protocol version constants."""
    LEAGUE_V2 = "league.v2"


class MessageTypes:
    """All message types per CONTRACTS.md specification."""
    # League Manager source
    ROUND_ANNOUNCEMENT = "ROUND_ANNOUNCEMENT"
    ROUND_COMPLETED = "ROUND_COMPLETED"
    LEAGUE_STANDINGS_UPDATE = "LEAGUE_STANDINGS_UPDATE"
    LEAGUE_COMPLETED = "LEAGUE_COMPLETED"
    LEAGUE_QUERY_RESPONSE = "LEAGUE_QUERY_RESPONSE"
    LEAGUE_ERROR = "LEAGUE_ERROR"
    LEAGUE_REGISTER_RESPONSE = "LEAGUE_REGISTER_RESPONSE"
    REFEREE_REGISTER_RESPONSE = "REFEREE_REGISTER_RESPONSE"
    MATCH_RESULT_ACK = "MATCH_RESULT_ACK"
    LEAGUE_STATUS = "LEAGUE_STATUS"

    # Referee source
    REFEREE_REGISTER_REQUEST = "REFEREE_REGISTER_REQUEST"
    GAME_INVITATION = "GAME_INVITATION"
    CHOOSE_PARITY_CALL = "CHOOSE_PARITY_CALL"
    GAME_OVER = "GAME_OVER"
    MATCH_RESULT_REPORT = "MATCH_RESULT_REPORT"
    GAME_ERROR = "GAME_ERROR"

    # Player source
    LEAGUE_REGISTER_REQUEST = "LEAGUE_REGISTER_REQUEST"
    GAME_JOIN_ACK = "GAME_JOIN_ACK"
    CHOOSE_PARITY_RESPONSE = "CHOOSE_PARITY_RESPONSE"
    LEAGUE_QUERY = "LEAGUE_QUERY"

    # Launcher source
    START_LEAGUE = "START_LEAGUE"


class ErrorCodes:
    """Error codes per CONTRACTS.md specification."""
    TIMEOUT_ERROR = "E001"
    MISSING_REQUIRED_FIELD = "E003"
    INVALID_PARITY_CHOICE = "E004"
    PLAYER_NOT_REGISTERED = "E005"
    CONNECTION_ERROR = "E009"
    AUTH_TOKEN_MISSING = "E011"
    AUTH_TOKEN_INVALID = "E012"
    INVALID_TIMESTAMP = "E021"


class GameResultStatus:
    """Game result status values per CONTRACTS.md."""
    WIN = "WIN"
    DRAW = "DRAW"
    TECHNICAL_LOSS = "TECHNICAL_LOSS"


class RegistrationStatus:
    """Registration response status values."""
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class LeagueStatus:
    """League status values."""
    PENDING = "PENDING"
    RUNNING = "running"
    COMPLETED = "completed"
