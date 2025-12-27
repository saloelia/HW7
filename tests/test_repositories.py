"""
Unit tests for data repositories.
Tests the repositories module from SHARED/league_sdk/repositories.py
"""

import sys
import os
import json
import tempfile
import shutil
import unittest
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from SHARED.league_sdk.repositories import (
    StandingsRepository,
    RoundsRepository,
    MatchRepository,
    PlayerHistoryRepository,
)


class TestStandingsRepository(unittest.TestCase):
    """Test cases for StandingsRepository."""

    def setUp(self):
        """Set up test fixtures with temp directory."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.repo = StandingsRepository("test_league", self.temp_dir)

    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_load_empty(self):
        """Test loading when no file exists."""
        standings = self.repo.load()
        self.assertEqual(standings["league_id"], "test_league")
        self.assertEqual(standings["standings"], [])
        self.assertEqual(standings["rounds_completed"], 0)

    def test_save_and_load(self):
        """Test saving and loading standings."""
        standings = {
            "league_id": "test_league",
            "standings": [{"player_id": "P01", "points": 3}],
            "version": 0
        }
        self.repo.save(standings)

        loaded = self.repo.load()
        self.assertEqual(loaded["standings"][0]["player_id"], "P01")
        self.assertEqual(loaded["version"], 1)

    def test_initialize_player(self):
        """Test initializing a new player."""
        self.repo.initialize_player("P01", "Player One")

        standing = self.repo.get_player_standing("P01")
        self.assertIsNotNone(standing)
        self.assertEqual(standing["player_id"], "P01")
        self.assertEqual(standing["display_name"], "Player One")
        self.assertEqual(standing["points"], 0)

    def test_initialize_player_idempotent(self):
        """Test that initializing same player twice doesn't duplicate."""
        self.repo.initialize_player("P01", "Player One")
        self.repo.initialize_player("P01", "Player One")

        standings = self.repo.load()
        count = sum(1 for s in standings["standings"] if s["player_id"] == "P01")
        self.assertEqual(count, 1)

    def test_update_player_win(self):
        """Test updating player after a win."""
        self.repo.initialize_player("P01", "Player One")
        self.repo.update_player("P01", "Player One", "WIN", 3)

        standing = self.repo.get_player_standing("P01")
        self.assertEqual(standing["wins"], 1)
        self.assertEqual(standing["points"], 3)
        self.assertEqual(standing["played"], 1)

    def test_update_player_loss(self):
        """Test updating player after a loss."""
        self.repo.initialize_player("P01", "Player One")
        self.repo.update_player("P01", "Player One", "LOSS", 0)

        standing = self.repo.get_player_standing("P01")
        self.assertEqual(standing["losses"], 1)
        self.assertEqual(standing["points"], 0)

    def test_update_player_draw(self):
        """Test updating player after a draw."""
        self.repo.initialize_player("P01", "Player One")
        self.repo.update_player("P01", "Player One", "DRAW", 1)

        standing = self.repo.get_player_standing("P01")
        self.assertEqual(standing["draws"], 1)
        self.assertEqual(standing["points"], 1)

    def test_standings_sorted_by_points(self):
        """Test that standings are sorted by points."""
        self.repo.initialize_player("P01", "Player One")
        self.repo.initialize_player("P02", "Player Two")

        self.repo.update_player("P01", "Player One", "WIN", 3)
        self.repo.update_player("P02", "Player Two", "WIN", 3)
        self.repo.update_player("P02", "Player Two", "WIN", 3)

        standings = self.repo.load()
        self.assertEqual(standings["standings"][0]["player_id"], "P02")
        self.assertEqual(standings["standings"][0]["rank"], 1)

    def test_get_nonexistent_player(self):
        """Test getting standing for non-existent player."""
        standing = self.repo.get_player_standing("UNKNOWN")
        self.assertIsNone(standing)


class TestRoundsRepository(unittest.TestCase):
    """Test cases for RoundsRepository."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.repo = RoundsRepository("test_league", self.temp_dir)

    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_load_empty(self):
        """Test loading when no file exists."""
        rounds = self.repo.load()
        self.assertEqual(rounds["league_id"], "test_league")
        self.assertEqual(rounds["rounds"], [])
        self.assertEqual(rounds["total_rounds"], 0)

    def test_add_round(self):
        """Test adding a round."""
        round_info = {
            "round_id": 1,
            "status": "completed",
            "matches": [{"match_id": "R1M1"}]
        }
        self.repo.add_round(round_info)

        rounds = self.repo.load()
        self.assertEqual(rounds["total_rounds"], 1)
        self.assertEqual(len(rounds["rounds"]), 1)

    def test_get_round(self):
        """Test getting a specific round."""
        self.repo.add_round({"round_id": 1, "status": "completed"})
        self.repo.add_round({"round_id": 2, "status": "running"})

        round_info = self.repo.get_round(2)
        self.assertIsNotNone(round_info)
        self.assertEqual(round_info["status"], "running")

    def test_get_nonexistent_round(self):
        """Test getting non-existent round."""
        round_info = self.repo.get_round(99)
        self.assertIsNone(round_info)

    def test_update_round(self):
        """Test updating a round."""
        self.repo.add_round({"round_id": 1, "status": "running"})
        self.repo.update_round(1, {"status": "completed"})

        round_info = self.repo.get_round(1)
        self.assertEqual(round_info["status"], "completed")


class TestMatchRepository(unittest.TestCase):
    """Test cases for MatchRepository."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.repo = MatchRepository("test_league", self.temp_dir)

    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_save_and_load_match(self):
        """Test saving and loading a match."""
        match_data = {
            "match_id": "R1M1",
            "player_a_id": "P01",
            "player_b_id": "P02",
            "winner_id": "P01"
        }
        self.repo.save_match("R1M1", match_data)

        loaded = self.repo.load_match("R1M1")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["winner_id"], "P01")

    def test_load_nonexistent_match(self):
        """Test loading non-existent match."""
        loaded = self.repo.load_match("UNKNOWN")
        self.assertIsNone(loaded)

    def test_list_matches(self):
        """Test listing all matches."""
        self.repo.save_match("R1M1", {"match_id": "R1M1"})
        self.repo.save_match("R1M2", {"match_id": "R1M2"})

        matches = self.repo.list_matches()
        self.assertEqual(len(matches), 2)
        self.assertIn("R1M1", matches)
        self.assertIn("R1M2", matches)


class TestPlayerHistoryRepository(unittest.TestCase):
    """Test cases for PlayerHistoryRepository."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.repo = PlayerHistoryRepository("P01", self.temp_dir)

    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_load_empty(self):
        """Test loading when no file exists."""
        history = self.repo.load()
        self.assertEqual(history["player_id"], "P01")
        self.assertEqual(history["stats"]["total_matches"], 0)
        self.assertEqual(history["matches"], [])

    def test_add_match_win(self):
        """Test adding a match with win result."""
        match_info = {
            "match_id": "R1M1",
            "opponent_id": "P02",
            "result": "WIN",
            "my_choice": "even",
            "opponent_choice": "odd"
        }
        self.repo.add_match(match_info)

        stats = self.repo.get_stats()
        self.assertEqual(stats["total_matches"], 1)
        self.assertEqual(stats["wins"], 1)

    def test_add_match_loss(self):
        """Test adding a match with loss result."""
        match_info = {
            "match_id": "R1M1",
            "opponent_id": "P02",
            "result": "LOSS",
            "opponent_choice": "even"
        }
        self.repo.add_match(match_info)

        stats = self.repo.get_stats()
        self.assertEqual(stats["losses"], 1)

    def test_opponent_history(self):
        """Test tracking opponent choices."""
        self.repo.add_match({
            "opponent_id": "P02",
            "result": "WIN",
            "opponent_choice": "even"
        })
        self.repo.add_match({
            "opponent_id": "P02",
            "result": "LOSS",
            "opponent_choice": "odd"
        })

        choices = self.repo.get_opponent_choices("P02")
        self.assertEqual(choices, ["even", "odd"])

    def test_get_opponent_choices_unknown(self):
        """Test getting choices for unknown opponent."""
        choices = self.repo.get_opponent_choices("UNKNOWN")
        self.assertEqual(choices, [])


if __name__ == "__main__":
    unittest.main()
