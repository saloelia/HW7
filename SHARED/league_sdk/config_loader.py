"""
Configuration loader with lazy loading and caching.
"""

import json
from pathlib import Path
from typing import Optional, Dict

from .config_models import (
    SystemConfig,
    NetworkConfig,
    SecurityConfig,
    TimeoutsConfig,
    RetryPolicyConfig,
    AgentsConfig,
    LeagueManagerConfig,
    RefereeConfig,
    PlayerConfig,
    LeagueConfig,
    ScoringConfig,
    ScheduleConfig,
    ParticipantsConfig,
    GamesRegistry,
    GameConfig,
)


# Default paths - can be overridden
DEFAULT_CONFIG_ROOT = Path(__file__).parent.parent / "config"


class ConfigLoader:
    """
    Loads and caches configuration from JSON files.
    Implements lazy loading pattern.
    """

    def __init__(self, config_root: Optional[Path] = None):
        """
        Initialize the config loader.

        Args:
            config_root: Root directory for config files. Defaults to SHARED/config.
        """
        self.root = config_root or DEFAULT_CONFIG_ROOT
        self._system: Optional[SystemConfig] = None
        self._agents: Optional[AgentsConfig] = None
        self._leagues: Dict[str, LeagueConfig] = {}
        self._games_registry: Optional[GamesRegistry] = None

    def load_system(self) -> SystemConfig:
        """Load global system configuration."""
        if self._system is not None:
            return self._system

        path = self.root / "system.json"
        if not path.exists():
            # Return defaults if file doesn't exist
            self._system = SystemConfig()
            return self._system

        data = json.loads(path.read_text(encoding="utf-8"))

        network = NetworkConfig(**data.get("network", {}))
        security = SecurityConfig(**data.get("security", {}))
        timeouts = TimeoutsConfig(**data.get("timeouts", {}))
        retry_policy = RetryPolicyConfig(**data.get("retry_policy", {}))

        self._system = SystemConfig(
            schema_version=data.get("schema_version", "1.0.0"),
            system_id=data.get("system_id", "league_system_prod"),
            protocol_version=data.get("protocol_version", "league.v2"),
            default_league_id=data.get("default_league_id", "league_2025_even_odd"),
            network=network,
            security=security,
            timeouts=timeouts,
            retry_policy=retry_policy,
        )

        return self._system

    def load_agents(self) -> AgentsConfig:
        """Load agents registry."""
        if self._agents is not None:
            return self._agents

        path = self.root / "agents" / "agents_config.json"
        if not path.exists():
            self._agents = AgentsConfig()
            return self._agents

        data = json.loads(path.read_text(encoding="utf-8"))

        # Parse league manager
        lm_data = data.get("league_manager", {})
        league_manager = LeagueManagerConfig(
            manager_id=lm_data.get("manager_id", "league_manager"),
            display_name=lm_data.get("display_name", "League Manager"),
            endpoint=lm_data.get("endpoint", "http://localhost:8000/mcp"),
            version=lm_data.get("version", "1.0.0"),
        )

        # Parse referees
        referees = []
        for ref_data in data.get("referees", []):
            referees.append(RefereeConfig(
                referee_id=ref_data.get("referee_id", ""),
                display_name=ref_data.get("display_name", ""),
                endpoint=ref_data.get("endpoint", ""),
                version=ref_data.get("version", "1.0.0"),
                game_types=ref_data.get("game_types", ["even_odd"]),
                max_concurrent_matches=ref_data.get("max_concurrent_matches", 2),
                active=ref_data.get("active", True),
            ))

        # Parse players
        players = []
        for player_data in data.get("players", []):
            players.append(PlayerConfig(
                player_id=player_data.get("player_id", ""),
                display_name=player_data.get("display_name", ""),
                version=player_data.get("version", "1.0.0"),
                preferred_leagues=player_data.get("preferred_leagues", []),
                game_types=player_data.get("game_types", ["even_odd"]),
                default_endpoint=player_data.get("default_endpoint", ""),
                active=player_data.get("active", True),
            ))

        self._agents = AgentsConfig(
            schema_version=data.get("schema_version", "1.0.0"),
            league_manager=league_manager,
            referees=referees,
            players=players,
        )

        return self._agents

    def load_league(self, league_id: str) -> LeagueConfig:
        """Load configuration for a specific league."""
        if league_id in self._leagues:
            return self._leagues[league_id]

        path = self.root / "leagues" / f"{league_id}.json"
        if not path.exists():
            # Return default config
            config = LeagueConfig(league_id=league_id)
            self._leagues[league_id] = config
            return config

        data = json.loads(path.read_text(encoding="utf-8"))

        scoring = ScoringConfig(**data.get("scoring", {}))
        schedule = ScheduleConfig(**data.get("schedule", {}))
        participants = ParticipantsConfig(**data.get("participants", {}))

        config = LeagueConfig(
            schema_version=data.get("schema_version", "1.0.0"),
            league_id=data.get("league_id", league_id),
            display_name=data.get("display_name", ""),
            game_type=data.get("game_type", "even_odd"),
            status=data.get("status", "PENDING"),
            scoring=scoring,
            schedule=schedule,
            participants=participants,
        )

        self._leagues[league_id] = config
        return config

    def load_games_registry(self) -> GamesRegistry:
        """Load the games registry."""
        if self._games_registry is not None:
            return self._games_registry

        path = self.root / "games" / "games_registry.json"
        if not path.exists():
            self._games_registry = GamesRegistry()
            return self._games_registry

        data = json.loads(path.read_text(encoding="utf-8"))

        games = []
        for game_data in data.get("games", []):
            games.append(GameConfig(
                game_type=game_data.get("game_type", ""),
                display_name=game_data.get("display_name", ""),
                rules_module=game_data.get("rules_module", ""),
                max_round_time_sec=game_data.get("max_round_time_sec", 60),
                min_players=game_data.get("min_players", 2),
                max_players=game_data.get("max_players", 2),
            ))

        self._games_registry = GamesRegistry(
            schema_version=data.get("schema_version", "1.0.0"),
            games=games,
        )

        return self._games_registry

    def get_referee_by_id(self, referee_id: str) -> Optional[RefereeConfig]:
        """Get a referee configuration by ID."""
        agents = self.load_agents()
        for ref in agents.referees:
            if ref.referee_id == referee_id:
                return ref
        return None

    def get_player_by_id(self, player_id: str) -> Optional[PlayerConfig]:
        """Get a player configuration by ID."""
        agents = self.load_agents()
        for player in agents.players:
            if player.player_id == player_id:
                return player
        return None

    def get_league_manager_endpoint(self) -> str:
        """Get the league manager endpoint URL."""
        agents = self.load_agents()
        return agents.league_manager.endpoint

    def clear_cache(self) -> None:
        """Clear all cached configurations."""
        self._system = None
        self._agents = None
        self._leagues = {}
        self._games_registry = None
