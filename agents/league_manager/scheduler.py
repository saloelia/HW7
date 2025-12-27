"""
Round-robin scheduler for the Even/Odd League.
Generates match schedules for all rounds.
"""

from typing import List, Dict, Any, Tuple
from itertools import combinations


def generate_round_robin_schedule(player_ids: List[str], referee_endpoints: List[str]) -> List[Dict[str, Any]]:
    """
    Generate a round-robin schedule where each player plays every other player once.

    Args:
        player_ids: List of player IDs
        referee_endpoints: List of referee endpoint URLs

    Returns:
        List of rounds, each containing matches
    """
    if len(player_ids) < 2:
        return []

    # Generate all possible pairings
    all_matches = list(combinations(player_ids, 2))

    # Distribute matches across rounds (2 matches per round if we have enough)
    matches_per_round = min(len(player_ids) // 2, len(referee_endpoints))
    if matches_per_round == 0:
        matches_per_round = 1

    rounds = []
    round_id = 1
    match_index = 0

    while match_index < len(all_matches):
        round_matches = []
        players_in_round = set()

        # Try to fill this round with matches
        temp_index = match_index
        while temp_index < len(all_matches) and len(round_matches) < matches_per_round:
            player_a, player_b = all_matches[temp_index]

            # Check if both players are available this round
            if player_a not in players_in_round and player_b not in players_in_round:
                referee_idx = len(round_matches) % len(referee_endpoints)
                match = {
                    "match_id": f"R{round_id}M{len(round_matches) + 1}",
                    "game_type": "even_odd",
                    "player_A_id": player_a,
                    "player_B_id": player_b,
                    "referee_endpoint": referee_endpoints[referee_idx],
                    "round_id": round_id
                }
                round_matches.append(match)
                players_in_round.add(player_a)
                players_in_round.add(player_b)

                # Remove this match from consideration
                all_matches.pop(temp_index)
            else:
                temp_index += 1

        if round_matches:
            rounds.append({
                "round_id": round_id,
                "matches": round_matches
            })
            round_id += 1
        else:
            # No valid matches could be scheduled, take the next available
            if match_index < len(all_matches):
                player_a, player_b = all_matches.pop(match_index)
                referee_idx = 0
                match = {
                    "match_id": f"R{round_id}M1",
                    "game_type": "even_odd",
                    "player_A_id": player_a,
                    "player_B_id": player_b,
                    "referee_endpoint": referee_endpoints[referee_idx],
                    "round_id": round_id
                }
                rounds.append({
                    "round_id": round_id,
                    "matches": [match]
                })
                round_id += 1

    return rounds


def calculate_total_rounds(num_players: int) -> int:
    """Calculate total rounds needed for round-robin with n players."""
    if num_players < 2:
        return 0
    # Each player plays n-1 games, total games = n*(n-1)/2
    # With k matches per round, rounds = ceil(total_games / k)
    total_matches = num_players * (num_players - 1) // 2
    # Assuming 2 matches per round (2 referees)
    matches_per_round = num_players // 2
    if matches_per_round == 0:
        matches_per_round = 1
    return (total_matches + matches_per_round - 1) // matches_per_round
