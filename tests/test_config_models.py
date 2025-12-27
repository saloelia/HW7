"""
Unit tests for configuration models.
Tests the config_models module from SHARED/league_sdk/config_models.py
"""

import sys
import os
import unittest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from SHARED.league_sdk.config_models import (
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
    PlayerStanding,
    MatchResult,
    RoundInfo,
    ProtocolVersion,
    MessageTypes,
    ErrorCodes,
    GameResultStatus,
    RegistrationStatus,
    LeagueStatus,
)


class TestNetworkConfig(unittest.TestCase):
    """Test cases for NetworkConfig."""

    def test_default_values(self):
        """Test default network configuration values."""
        config = NetworkConfig()
        self.assertEqual(config.base_host, "localhost")
        self.assertEqual(config.default_league_manager_port, 8000)
        self.assertEqual(config.default_referee_port_range, [8001, 8099])
        self.assertEqual(config.default_player_port_range, [8100, 8199])

    def test_custom_values(self):
        """Test custom network configuration."""
        config = NetworkConfig(
            base_host="0.0.0.0",
            default_league_manager_port=9000
        )
        self.assertEqual(config.base_host, "0.0.0.0")
        self.assertEqual(config.default_league_manager_port, 9000)


class TestSecurityConfig(unittest.TestCase):
    """Test cases for SecurityConfig."""

    def test_default_values(self):
        """Test default security configuration."""
        config = SecurityConfig()
        self.assertTrue(config.enable_auth_tokens)
        self.assertEqual(config.token_length, 32)
        self.assertEqual(config.token_ttl_hours, 24)


class TestTimeoutsConfig(unittest.TestCase):
    """Test cases for TimeoutsConfig."""

    def test_default_values(self):
        """Test default timeout values per CONTRACTS.md."""
        config = TimeoutsConfig()
        self.assertEqual(config.register_referee_timeout_sec, 10)
        self.assertEqual(config.register_player_timeout_sec, 10)
        self.assertEqual(config.game_join_ack_timeout_sec, 5)  # Per spec
        self.assertEqual(config.move_timeout_sec, 30)  # Per spec
        self.assertEqual(config.generic_response_timeout_sec, 10)


class TestRetryPolicyConfig(unittest.TestCase):
    """Test cases for RetryPolicyConfig."""

    def test_default_values(self):
        """Test default retry policy configuration."""
        config = RetryPolicyConfig()
        self.assertEqual(config.max_retries, 3)
        self.assertEqual(config.backoff_strategy, "exponential")
        self.assertEqual(config.initial_delay_ms, 100)
        self.assertEqual(config.max_delay_ms, 5000)


class TestSystemConfig(unittest.TestCase):
    """Test cases for SystemConfig."""

    def test_default_values(self):
        """Test default system configuration."""
        config = SystemConfig()
        self.assertEqual(config.schema_version, "1.0.0")
        self.assertEqual(config.protocol_version, "league.v2")
        self.assertIsInstance(config.network, NetworkConfig)
        self.assertIsInstance(config.security, SecurityConfig)
        self.assertIsInstance(config.timeouts, TimeoutsConfig)
        self.assertIsInstance(config.retry_policy, RetryPolicyConfig)


class TestRefereeConfig(unittest.TestCase):
    """Test cases for RefereeConfig."""

    def test_default_values(self):
        """Test default referee configuration."""
        config = RefereeConfig()
        self.assertEqual(config.referee_id, "")
        self.assertEqual(config.game_types, ["even_odd"])
        self.assertEqual(config.max_concurrent_matches, 2)
        self.assertTrue(config.active)

    def test_custom_values(self):
        """Test custom referee configuration."""
        config = RefereeConfig(
            referee_id="REF01",
            display_name="Referee Alpha",
            endpoint="http://localhost:8001/mcp"
        )
        self.assertEqual(config.referee_id, "REF01")
        self.assertEqual(config.display_name, "Referee Alpha")


class TestPlayerConfig(unittest.TestCase):
    """Test cases for PlayerConfig."""

    def test_default_values(self):
        """Test default player configuration."""
        config = PlayerConfig()
        self.assertEqual(config.player_id, "")
        self.assertEqual(config.game_types, ["even_odd"])
        self.assertTrue(config.active)


class TestScoringConfig(unittest.TestCase):
    """Test cases for ScoringConfig."""

    def test_default_values(self):
        """Test default scoring configuration."""
        config = ScoringConfig()
        self.assertEqual(config.win_points, 3)
        self.assertEqual(config.draw_points, 1)
        self.assertEqual(config.loss_points, 0)
        self.assertEqual(config.technical_loss_points, 0)


class TestLeagueConfig(unittest.TestCase):
    """Test cases for LeagueConfig."""

    def test_default_values(self):
        """Test default league configuration."""
        config = LeagueConfig()
        self.assertEqual(config.game_type, "even_odd")
        self.assertEqual(config.status, "PENDING")
        self.assertIsInstance(config.scoring, ScoringConfig)
        self.assertIsInstance(config.schedule, ScheduleConfig)
        self.assertIsInstance(config.participants, ParticipantsConfig)


class TestPlayerStanding(unittest.TestCase):
    """Test cases for PlayerStanding data model."""

    def test_default_values(self):
        """Test default player standing values."""
        standing = PlayerStanding()
        self.assertEqual(standing.rank, 0)
        self.assertEqual(standing.player_id, "")
        self.assertEqual(standing.played, 0)
        self.assertEqual(standing.wins, 0)
        self.assertEqual(standing.draws, 0)
        self.assertEqual(standing.losses, 0)
        self.assertEqual(standing.points, 0)

    def test_custom_values(self):
        """Test custom player standing."""
        standing = PlayerStanding(
            rank=1,
            player_id="P01",
            display_name="Champion",
            played=3,
            wins=3,
            points=9
        )
        self.assertEqual(standing.rank, 1)
        self.assertEqual(standing.wins, 3)
        self.assertEqual(standing.points, 9)


class TestMatchResult(unittest.TestCase):
    """Test cases for MatchResult data model."""

    def test_default_values(self):
        """Test default match result values."""
        result = MatchResult()
        self.assertEqual(result.status, "PENDING")
        self.assertIsNone(result.winner_id)
        self.assertEqual(result.choices, {})

    def test_custom_values(self):
        """Test custom match result."""
        result = MatchResult(
            match_id="R1M1",
            player_a_id="P01",
            player_b_id="P02",
            winner_id="P01",
            status="WIN"
        )
        self.assertEqual(result.winner_id, "P01")
        self.assertEqual(result.status, "WIN")


class TestRoundInfo(unittest.TestCase):
    """Test cases for RoundInfo data model."""

    def test_default_values(self):
        """Test default round info values."""
        info = RoundInfo()
        self.assertEqual(info.round_id, 0)
        self.assertEqual(info.status, "PENDING")
        self.assertEqual(info.matches, [])


class TestProtocolConstants(unittest.TestCase):
    """Test cases for protocol constants."""

    def test_protocol_version(self):
        """Test protocol version constant."""
        self.assertEqual(ProtocolVersion.LEAGUE_V2, "league.v2")

    def test_message_types(self):
        """Test message type constants."""
        self.assertEqual(MessageTypes.GAME_INVITATION, "GAME_INVITATION")
        self.assertEqual(MessageTypes.CHOOSE_PARITY_CALL, "CHOOSE_PARITY_CALL")
        self.assertEqual(MessageTypes.GAME_OVER, "GAME_OVER")
        self.assertEqual(MessageTypes.START_LEAGUE, "START_LEAGUE")

    def test_error_codes(self):
        """Test error code constants."""
        self.assertEqual(ErrorCodes.TIMEOUT_ERROR, "E001")
        self.assertEqual(ErrorCodes.INVALID_PARITY_CHOICE, "E004")
        self.assertEqual(ErrorCodes.AUTH_TOKEN_INVALID, "E012")

    def test_game_result_status(self):
        """Test game result status constants."""
        self.assertEqual(GameResultStatus.WIN, "WIN")
        self.assertEqual(GameResultStatus.DRAW, "DRAW")
        self.assertEqual(GameResultStatus.TECHNICAL_LOSS, "TECHNICAL_LOSS")

    def test_registration_status(self):
        """Test registration status constants."""
        self.assertEqual(RegistrationStatus.ACCEPTED, "ACCEPTED")
        self.assertEqual(RegistrationStatus.REJECTED, "REJECTED")

    def test_league_status(self):
        """Test league status constants."""
        self.assertEqual(LeagueStatus.PENDING, "PENDING")
        self.assertEqual(LeagueStatus.RUNNING, "running")
        self.assertEqual(LeagueStatus.COMPLETED, "completed")


if __name__ == "__main__":
    unittest.main()
