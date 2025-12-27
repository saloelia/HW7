"""
Unit tests for the smart strategy.
Tests the SmartStrategy class from agents/player/strategy.py
"""

import sys
import os
import unittest
from unittest.mock import patch

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.player.strategy import SmartStrategy, get_strategy


class TestSmartStrategy(unittest.TestCase):
    """Test cases for SmartStrategy class."""

    def setUp(self):
        """Set up test fixtures."""
        self.strategy = SmartStrategy()

    def test_initialization(self):
        """Test strategy initialization."""
        self.assertEqual(self.strategy.opponent_histories, {})
        self.assertEqual(self.strategy.my_history, [])
        self.assertEqual(self.strategy.last_results, [])

    def test_record_opponent_choice(self):
        """Test recording opponent choices."""
        self.strategy.record_opponent_choice("P02", "even")
        self.strategy.record_opponent_choice("P02", "odd")
        self.strategy.record_opponent_choice("P03", "even")

        self.assertEqual(self.strategy.opponent_histories["P02"], ["even", "odd"])
        self.assertEqual(self.strategy.opponent_histories["P03"], ["even"])

    def test_record_my_choice(self):
        """Test recording own choices."""
        self.strategy.record_my_choice("even")
        self.strategy.record_my_choice("odd")

        self.assertEqual(self.strategy.my_history, ["even", "odd"])

    def test_record_result(self):
        """Test recording results."""
        self.strategy.record_result("WIN")
        self.strategy.record_result("LOSS")

        self.assertEqual(self.strategy.last_results, ["WIN", "LOSS"])

    def test_record_result_limit(self):
        """Test that only last 20 results are kept."""
        for i in range(25):
            self.strategy.record_result("WIN")

        self.assertEqual(len(self.strategy.last_results), 20)

    def test_get_opponent_history(self):
        """Test getting opponent history."""
        self.assertEqual(self.strategy.get_opponent_history("P02"), [])

        self.strategy.record_opponent_choice("P02", "even")
        self.assertEqual(self.strategy.get_opponent_history("P02"), ["even"])

    def test_detect_bias_even(self):
        """Test detecting bias toward even."""
        choices = ["even", "even", "even", "even", "odd"]  # 80% even
        bias = self.strategy._detect_bias(choices)
        self.assertEqual(bias, "even")

    def test_detect_bias_odd(self):
        """Test detecting bias toward odd."""
        choices = ["odd", "odd", "odd", "odd", "even"]  # 80% odd
        bias = self.strategy._detect_bias(choices)
        self.assertEqual(bias, "odd")

    def test_detect_bias_none(self):
        """Test no bias detected."""
        choices = ["even", "odd", "even", "odd", "even"]  # 60% even (borderline)
        bias = self.strategy._detect_bias(choices)
        self.assertIsNone(bias)

    def test_detect_bias_insufficient_data(self):
        """Test bias detection with insufficient data."""
        choices = ["even", "odd"]  # Only 2 choices
        bias = self.strategy._detect_bias(choices)
        self.assertIsNone(bias)

    def test_detect_alternating_pattern(self):
        """Test detecting alternating pattern."""
        choices = ["even", "odd", "even", "odd", "even", "odd"]
        prediction = self.strategy._detect_alternating_pattern(choices)
        self.assertEqual(prediction, "even")  # Opposite of last

    def test_detect_alternating_pattern_broken(self):
        """Test that broken alternating pattern is not detected."""
        choices = ["even", "odd", "even", "even", "odd"]
        prediction = self.strategy._detect_alternating_pattern(choices)
        self.assertIsNone(prediction)

    def test_detect_streak(self):
        """Test detecting streak pattern."""
        choices = ["even", "even", "even"]
        prediction = self.strategy._detect_streak(choices)
        self.assertEqual(prediction, "odd")  # Expect switch after moderate streak

    def test_detect_long_streak(self):
        """Test detecting long streak pattern."""
        choices = ["even", "even", "even", "even", "even"]
        prediction = self.strategy._detect_streak(choices)
        self.assertEqual(prediction, "even")  # Long streak might continue

    def test_detect_streak_insufficient_data(self):
        """Test streak detection with insufficient data."""
        choices = ["even", "odd"]
        prediction = self.strategy._detect_streak(choices)
        self.assertIsNone(prediction)

    def test_analyze_recent_pattern_repeat(self):
        """Test analyzing recent pattern - repeat tendency."""
        choices = ["even", "even", "odd", "odd", "even", "even", "odd", "odd"]
        prediction = self.strategy._analyze_recent_pattern(choices)
        # With equal transitions, should return None or predict based on pattern
        self.assertIn(prediction, [None, "even", "odd"])

    def test_choose_returns_valid_choice(self):
        """Test that choose always returns a valid choice."""
        for _ in range(100):
            choice = self.strategy.choose("P02")
            self.assertIn(choice, ["even", "odd"])

    def test_choose_records_choice(self):
        """Test that choose records the choice made."""
        self.strategy.choose("P02")
        self.assertEqual(len(self.strategy.my_history), 1)
        self.assertIn(self.strategy.my_history[0], ["even", "odd"])

    def test_choose_with_history(self):
        """Test choosing with opponent history."""
        # Set up predictable alternating history
        for choice in ["even", "odd", "even", "odd", "even", "odd"]:
            self.strategy.record_opponent_choice("P02", choice)

        choice = self.strategy.choose("P02")
        self.assertIn(choice, ["even", "odd"])

    def test_update_from_match_result(self):
        """Test updating strategy after a match."""
        self.strategy.update_from_match_result("P02", "even", "odd", "WIN")

        self.assertEqual(self.strategy.opponent_histories["P02"], ["odd"])
        self.assertEqual(self.strategy.last_results, ["WIN"])

    @patch('agents.player.strategy.random.random')
    def test_weighted_random_base_probability(self, mock_random):
        """Test weighted random with no history (base 50/50)."""
        strategy = SmartStrategy()

        mock_random.return_value = 0.49
        self.assertEqual(strategy._weighted_random(), "even")

        mock_random.return_value = 0.51
        self.assertEqual(strategy._weighted_random(), "odd")


class TestGetStrategy(unittest.TestCase):
    """Test cases for get_strategy function."""

    def test_get_strategy_returns_instance(self):
        """Test that get_strategy returns a SmartStrategy instance."""
        strategy = get_strategy()
        self.assertIsInstance(strategy, SmartStrategy)

    def test_get_strategy_singleton(self):
        """Test that get_strategy returns the same instance."""
        strategy1 = get_strategy()
        strategy2 = get_strategy()
        self.assertIs(strategy1, strategy2)


class TestStrategyEdgeCases(unittest.TestCase):
    """Edge case tests for SmartStrategy."""

    def test_choose_unknown_opponent(self):
        """Test choosing against unknown opponent."""
        strategy = SmartStrategy()
        choice = strategy.choose("unknown_player")
        self.assertIn(choice, ["even", "odd"])

    def test_empty_opponent_id(self):
        """Test with empty opponent ID."""
        strategy = SmartStrategy()
        choice = strategy.choose("")
        self.assertIn(choice, ["even", "odd"])

    def test_context_parameter(self):
        """Test that context parameter is accepted."""
        strategy = SmartStrategy()
        context = {"round_id": 1, "standings": {}}
        choice = strategy.choose("P02", context)
        self.assertIn(choice, ["even", "odd"])


if __name__ == "__main__":
    unittest.main()
