"""
Unit tests for the round-robin scheduler.
Tests the scheduler module from agents/league_manager/scheduler.py
"""

import sys
import os
import unittest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.league_manager.scheduler import (
    generate_round_robin_schedule,
    calculate_total_rounds
)


class TestGenerateRoundRobinSchedule(unittest.TestCase):
    """Test cases for generate_round_robin_schedule function."""

    def test_schedule_with_four_players(self):
        """Test scheduling with 4 players."""
        players = ["P01", "P02", "P03", "P04"]
        referees = ["http://localhost:8001/mcp", "http://localhost:8002/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        # Should have all combinations: 4*3/2 = 6 matches
        all_matches = []
        for round_info in schedule:
            all_matches.extend(round_info["matches"])

        self.assertEqual(len(all_matches), 6)

        # Verify all pairs are scheduled
        pairs = set()
        for match in all_matches:
            pair = tuple(sorted([match["player_A_id"], match["player_B_id"]]))
            pairs.add(pair)

        expected_pairs = {
            ("P01", "P02"), ("P01", "P03"), ("P01", "P04"),
            ("P02", "P03"), ("P02", "P04"), ("P03", "P04")
        }
        self.assertEqual(pairs, expected_pairs)

    def test_schedule_with_two_players(self):
        """Test scheduling with minimum players."""
        players = ["P01", "P02"]
        referees = ["http://localhost:8001/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        self.assertEqual(len(schedule), 1)
        self.assertEqual(len(schedule[0]["matches"]), 1)

        match = schedule[0]["matches"][0]
        self.assertIn(match["player_A_id"], ["P01", "P02"])
        self.assertIn(match["player_B_id"], ["P01", "P02"])

    def test_schedule_with_one_player(self):
        """Test scheduling with single player (should be empty)."""
        players = ["P01"]
        referees = ["http://localhost:8001/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        self.assertEqual(schedule, [])

    def test_schedule_with_no_players(self):
        """Test scheduling with no players."""
        players = []
        referees = ["http://localhost:8001/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        self.assertEqual(schedule, [])

    def test_match_structure(self):
        """Test that matches have correct structure."""
        players = ["P01", "P02", "P03"]
        referees = ["http://localhost:8001/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        for round_info in schedule:
            self.assertIn("round_id", round_info)
            self.assertIn("matches", round_info)

            for match in round_info["matches"]:
                self.assertIn("match_id", match)
                self.assertIn("game_type", match)
                self.assertIn("player_A_id", match)
                self.assertIn("player_B_id", match)
                self.assertIn("referee_endpoint", match)
                self.assertIn("round_id", match)
                self.assertEqual(match["game_type"], "even_odd")

    def test_match_id_format(self):
        """Test that match IDs follow expected format."""
        players = ["P01", "P02", "P03", "P04"]
        referees = ["http://localhost:8001/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        for round_info in schedule:
            for match in round_info["matches"]:
                # Match ID should be like R1M1, R1M2, etc.
                match_id = match["match_id"]
                self.assertTrue(match_id.startswith("R"))
                self.assertIn("M", match_id)

    def test_referee_distribution(self):
        """Test that referees are distributed among matches."""
        players = ["P01", "P02", "P03", "P04"]
        referees = [
            "http://localhost:8001/mcp",
            "http://localhost:8002/mcp"
        ]

        schedule = generate_round_robin_schedule(players, referees)

        referee_counts = {ref: 0 for ref in referees}
        for round_info in schedule:
            for match in round_info["matches"]:
                if match["referee_endpoint"] in referee_counts:
                    referee_counts[match["referee_endpoint"]] += 1

        # Both referees should be used
        for count in referee_counts.values():
            self.assertGreater(count, 0)

    def test_no_player_plays_twice_in_round(self):
        """Test that no player appears twice in the same round."""
        players = ["P01", "P02", "P03", "P04"]
        referees = ["http://localhost:8001/mcp", "http://localhost:8002/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        for round_info in schedule:
            players_in_round = []
            for match in round_info["matches"]:
                players_in_round.append(match["player_A_id"])
                players_in_round.append(match["player_B_id"])

            # No duplicates in the round
            self.assertEqual(len(players_in_round), len(set(players_in_round)))


class TestCalculateTotalRounds(unittest.TestCase):
    """Test cases for calculate_total_rounds function."""

    def test_two_players(self):
        """Test total rounds for 2 players."""
        # 2 players = 1 match total, 1 match per round
        result = calculate_total_rounds(2)
        self.assertEqual(result, 1)

    def test_four_players(self):
        """Test total rounds for 4 players."""
        # 4 players = 6 matches total, 2 matches per round = 3 rounds
        result = calculate_total_rounds(4)
        self.assertEqual(result, 3)

    def test_three_players(self):
        """Test total rounds for 3 players (odd number)."""
        # 3 players = 3 matches total, 1 match per round = 3 rounds
        result = calculate_total_rounds(3)
        self.assertGreaterEqual(result, 3)

    def test_one_player(self):
        """Test total rounds for 1 player."""
        result = calculate_total_rounds(1)
        self.assertEqual(result, 0)

    def test_zero_players(self):
        """Test total rounds for 0 players."""
        result = calculate_total_rounds(0)
        self.assertEqual(result, 0)

    def test_large_number(self):
        """Test total rounds for large number of players."""
        result = calculate_total_rounds(10)
        # 10 players = 45 matches, 5 per round = 9 rounds
        self.assertGreater(result, 0)
        self.assertLess(result, 100)


class TestSchedulerEdgeCases(unittest.TestCase):
    """Edge case tests for scheduler."""

    def test_single_referee(self):
        """Test with single referee."""
        players = ["P01", "P02", "P03", "P04"]
        referees = ["http://localhost:8001/mcp"]

        schedule = generate_round_robin_schedule(players, referees)

        # Should still schedule all matches
        all_matches = []
        for round_info in schedule:
            all_matches.extend(round_info["matches"])
        self.assertEqual(len(all_matches), 6)

    def test_many_referees(self):
        """Test with more referees than needed."""
        players = ["P01", "P02"]
        referees = [f"http://localhost:{8001+i}/mcp" for i in range(10)]

        schedule = generate_round_robin_schedule(players, referees)

        # Should still work with excess referees
        self.assertEqual(len(schedule[0]["matches"]), 1)


if __name__ == "__main__":
    unittest.main()
