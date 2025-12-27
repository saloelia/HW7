"""
Unit tests for Even/Odd game logic.
Tests the EvenOddGame class from agents/referee/game_logic.py
"""

import sys
import os
import unittest
from unittest.mock import patch

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.referee.game_logic import EvenOddGame


class TestEvenOddGame(unittest.TestCase):
    """Test cases for EvenOddGame class."""

    def setUp(self):
        """Set up test fixtures."""
        self.game = EvenOddGame("R1M1", "P01", "P02")

    def test_initialization(self):
        """Test game initialization."""
        self.assertEqual(self.game.match_id, "R1M1")
        self.assertEqual(self.game.player_a_id, "P01")
        self.assertEqual(self.game.player_b_id, "P02")
        self.assertEqual(self.game.status, "waiting")
        self.assertIsNone(self.game.drawn_number)
        self.assertIsNone(self.game.winner_id)
        self.assertEqual(self.game.choices, {})

    def test_set_choice_valid(self):
        """Test setting valid choices."""
        self.assertTrue(self.game.set_choice("P01", "even"))
        self.assertTrue(self.game.set_choice("P02", "odd"))
        self.assertEqual(self.game.choices["P01"], "even")
        self.assertEqual(self.game.choices["P02"], "odd")

    def test_set_choice_case_insensitive(self):
        """Test that choices are case-insensitive."""
        self.assertTrue(self.game.set_choice("P01", "EVEN"))
        self.assertTrue(self.game.set_choice("P02", "ODD"))
        self.assertEqual(self.game.choices["P01"], "even")
        self.assertEqual(self.game.choices["P02"], "odd")

    def test_set_choice_with_whitespace(self):
        """Test that whitespace is trimmed from choices."""
        self.assertTrue(self.game.set_choice("P01", "  even  "))
        self.assertEqual(self.game.choices["P01"], "even")

    def test_set_choice_invalid_player(self):
        """Test rejecting choice from unknown player."""
        self.assertFalse(self.game.set_choice("P99", "even"))

    def test_set_choice_invalid_value(self):
        """Test rejecting invalid choice values."""
        self.assertFalse(self.game.set_choice("P01", "maybe"))
        self.assertFalse(self.game.set_choice("P01", ""))
        self.assertFalse(self.game.set_choice("P01", "123"))

    def test_has_all_choices(self):
        """Test checking if all choices are made."""
        self.assertFalse(self.game.has_all_choices())
        self.game.set_choice("P01", "even")
        self.assertFalse(self.game.has_all_choices())
        self.game.set_choice("P02", "odd")
        self.assertTrue(self.game.has_all_choices())

    def test_draw_number_range(self):
        """Test that drawn number is between 1 and 10."""
        for _ in range(100):
            game = EvenOddGame("test", "A", "B")
            num = game.draw_number()
            self.assertGreaterEqual(num, 1)
            self.assertLessEqual(num, 10)
            self.assertEqual(game.drawn_number, num)

    def test_get_parity(self):
        """Test parity detection."""
        self.assertEqual(EvenOddGame.get_parity(2), "even")
        self.assertEqual(EvenOddGame.get_parity(4), "even")
        self.assertEqual(EvenOddGame.get_parity(10), "even")
        self.assertEqual(EvenOddGame.get_parity(1), "odd")
        self.assertEqual(EvenOddGame.get_parity(3), "odd")
        self.assertEqual(EvenOddGame.get_parity(9), "odd")

    @patch('agents.referee.game_logic.random.randint')
    def test_determine_winner_player_a_wins(self, mock_randint):
        """Test winner determination when player A wins."""
        mock_randint.return_value = 8  # Even number
        self.game.set_choice("P01", "even")
        self.game.set_choice("P02", "odd")

        winner_id, status, reason = self.game.determine_winner()

        self.assertEqual(winner_id, "P01")
        self.assertEqual(status, "WIN")
        self.assertIn("P01", reason)
        self.assertEqual(self.game.status, "completed")

    @patch('agents.referee.game_logic.random.randint')
    def test_determine_winner_player_b_wins(self, mock_randint):
        """Test winner determination when player B wins."""
        mock_randint.return_value = 7  # Odd number
        self.game.set_choice("P01", "even")
        self.game.set_choice("P02", "odd")

        winner_id, status, reason = self.game.determine_winner()

        self.assertEqual(winner_id, "P02")
        self.assertEqual(status, "WIN")
        self.assertIn("P02", reason)

    @patch('agents.referee.game_logic.random.randint')
    def test_determine_winner_draw_both_match(self, mock_randint):
        """Test draw when both players match."""
        mock_randint.return_value = 8  # Even number
        self.game.set_choice("P01", "even")
        self.game.set_choice("P02", "even")

        winner_id, status, reason = self.game.determine_winner()

        self.assertIsNone(winner_id)
        self.assertEqual(status, "DRAW")

    @patch('agents.referee.game_logic.random.randint')
    def test_determine_winner_draw_neither_match(self, mock_randint):
        """Test draw when neither player matches."""
        mock_randint.return_value = 8  # Even number
        self.game.set_choice("P01", "odd")
        self.game.set_choice("P02", "odd")

        winner_id, status, reason = self.game.determine_winner()

        self.assertIsNone(winner_id)
        self.assertEqual(status, "DRAW")

    def test_determine_winner_technical_loss_player_a_timeout(self):
        """Test technical loss when player A doesn't respond."""
        self.game.set_choice("P02", "even")
        # P01 doesn't make a choice

        winner_id, status, reason = self.game.determine_winner()

        self.assertEqual(winner_id, "P02")
        self.assertEqual(status, "TECHNICAL_LOSS")
        self.assertIn("P01", reason)

    def test_determine_winner_technical_loss_player_b_timeout(self):
        """Test technical loss when player B doesn't respond."""
        self.game.set_choice("P01", "even")
        # P02 doesn't make a choice

        winner_id, status, reason = self.game.determine_winner()

        self.assertEqual(winner_id, "P01")
        self.assertEqual(status, "TECHNICAL_LOSS")
        self.assertIn("P02", reason)

    def test_determine_winner_both_timeout(self):
        """Test technical loss when both players timeout."""
        winner_id, status, reason = self.game.determine_winner()

        self.assertIsNone(winner_id)
        self.assertEqual(status, "TECHNICAL_LOSS")
        self.assertIn("Both", reason)

    @patch('agents.referee.game_logic.random.randint')
    def test_get_game_result(self, mock_randint):
        """Test getting complete game result."""
        mock_randint.return_value = 6
        self.game.set_choice("P01", "even")
        self.game.set_choice("P02", "odd")

        result = self.game.get_game_result()

        self.assertEqual(result["status"], "WIN")
        self.assertEqual(result["winner_player_id"], "P01")
        self.assertEqual(result["drawn_number"], 6)
        self.assertEqual(result["number_parity"], "even")
        self.assertEqual(result["choices"]["P01"], "even")
        self.assertEqual(result["choices"]["P02"], "odd")

    @patch('agents.referee.game_logic.random.randint')
    def test_get_match_result_for_league_win(self, mock_randint):
        """Test league result format for a win."""
        mock_randint.return_value = 8
        self.game.set_choice("P01", "even")
        self.game.set_choice("P02", "odd")

        result = self.game.get_match_result_for_league()

        self.assertEqual(result["winner"], "P01")
        self.assertEqual(result["status"], "WIN")
        self.assertEqual(result["score"]["P01"], 3)
        self.assertEqual(result["score"]["P02"], 0)

    @patch('agents.referee.game_logic.random.randint')
    def test_get_match_result_for_league_draw(self, mock_randint):
        """Test league result format for a draw."""
        mock_randint.return_value = 8
        self.game.set_choice("P01", "even")
        self.game.set_choice("P02", "even")

        result = self.game.get_match_result_for_league()

        self.assertIsNone(result["winner"])
        self.assertEqual(result["status"], "DRAW")
        self.assertEqual(result["score"]["P01"], 1)
        self.assertEqual(result["score"]["P02"], 1)

    def test_technical_loss_for_player(self):
        """Test awarding technical loss to a specific player."""
        result = self.game.technical_loss_for_player("P01")

        self.assertEqual(result["status"], "TECHNICAL_LOSS")
        self.assertEqual(result["winner_player_id"], "P02")
        self.assertIn("P01", result["reason"])
        self.assertEqual(self.game.winner_id, "P02")
        self.assertEqual(self.game.status, "technical_loss")


class TestEvenOddGameEdgeCases(unittest.TestCase):
    """Edge case tests for EvenOddGame."""

    def test_overwrite_choice(self):
        """Test that a player can change their choice."""
        game = EvenOddGame("test", "P01", "P02")
        game.set_choice("P01", "even")
        self.assertEqual(game.choices["P01"], "even")

        game.set_choice("P01", "odd")
        self.assertEqual(game.choices["P01"], "odd")

    def test_empty_player_ids(self):
        """Test game with empty player IDs."""
        game = EvenOddGame("test", "", "")
        self.assertFalse(game.set_choice("P01", "even"))

    def test_special_characters_in_ids(self):
        """Test game with special characters in IDs."""
        game = EvenOddGame("R1-M1", "player:01", "player:02")
        self.assertTrue(game.set_choice("player:01", "even"))
        self.assertEqual(game.choices["player:01"], "even")


if __name__ == "__main__":
    unittest.main()
