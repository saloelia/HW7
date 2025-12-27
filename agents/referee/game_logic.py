"""
Even/Odd game logic for the referee.
Handles the game rules and winner determination.
"""

import random
from typing import Dict, Any, Optional, Tuple


class EvenOddGame:
    """
    Even/Odd game implementation.

    Rules:
    - Each player chooses "even" or "odd"
    - Referee draws a random number 1-10
    - Player whose choice matches the parity of the drawn number wins
    - If both choose same parity, the choice is still compared to the number
    """

    def __init__(self, match_id: str, player_a_id: str, player_b_id: str):
        self.match_id = match_id
        self.player_a_id = player_a_id
        self.player_b_id = player_b_id

        self.choices: Dict[str, str] = {}  # player_id -> "even" or "odd"
        self.drawn_number: Optional[int] = None
        self.winner_id: Optional[str] = None
        self.status: str = "waiting"  # waiting, playing, completed, technical_loss

    def set_choice(self, player_id: str, choice: str) -> bool:
        """
        Record a player's parity choice.

        Args:
            player_id: The player making the choice
            choice: "even" or "odd"

        Returns:
            True if valid choice recorded, False otherwise
        """
        if player_id not in [self.player_a_id, self.player_b_id]:
            return False

        choice = choice.lower().strip()
        if choice not in ["even", "odd"]:
            return False

        self.choices[player_id] = choice
        return True

    def has_all_choices(self) -> bool:
        """Check if both players have made their choices."""
        return (
            self.player_a_id in self.choices and
            self.player_b_id in self.choices
        )

    def draw_number(self) -> int:
        """Draw a random number 1-10."""
        self.drawn_number = random.randint(1, 10)
        return self.drawn_number

    @staticmethod
    def get_parity(number: int) -> str:
        """Get the parity of a number."""
        return "even" if number % 2 == 0 else "odd"

    def determine_winner(self) -> Tuple[Optional[str], str, str]:
        """
        Determine the winner based on choices and drawn number.

        Returns:
            Tuple of (winner_id or None for draw, status, reason)
        """
        if self.drawn_number is None:
            self.draw_number()

        number_parity = self.get_parity(self.drawn_number)

        choice_a = self.choices.get(self.player_a_id)
        choice_b = self.choices.get(self.player_b_id)

        # Check for technical loss (missing choices)
        if choice_a is None and choice_b is None:
            self.status = "technical_loss"
            return None, "TECHNICAL_LOSS", "Both players failed to respond"

        if choice_a is None:
            self.winner_id = self.player_b_id
            self.status = "technical_loss"
            return self.winner_id, "TECHNICAL_LOSS", f"{self.player_a_id} failed to respond"

        if choice_b is None:
            self.winner_id = self.player_a_id
            self.status = "technical_loss"
            return self.winner_id, "TECHNICAL_LOSS", f"{self.player_b_id} failed to respond"

        # Both made choices - determine winner by matching parity
        a_matches = (choice_a == number_parity)
        b_matches = (choice_b == number_parity)

        if a_matches and not b_matches:
            self.winner_id = self.player_a_id
            self.status = "completed"
            reason = f"{self.player_a_id} chose {choice_a}, number was {self.drawn_number} ({number_parity})"
            return self.winner_id, "WIN", reason

        elif b_matches and not a_matches:
            self.winner_id = self.player_b_id
            self.status = "completed"
            reason = f"{self.player_b_id} chose {choice_b}, number was {self.drawn_number} ({number_parity})"
            return self.winner_id, "WIN", reason

        else:
            # Both matched or neither matched - draw
            self.winner_id = None
            self.status = "completed"
            reason = f"Both chose {choice_a}/{choice_b}, number was {self.drawn_number} ({number_parity})"
            return None, "DRAW", reason

    def get_game_result(self) -> Dict[str, Any]:
        """Get the complete game result."""
        winner_id, status, reason = self.determine_winner()

        return {
            "status": status,
            "winner_player_id": winner_id,
            "drawn_number": self.drawn_number,
            "number_parity": self.get_parity(self.drawn_number) if self.drawn_number else "",
            "choices": self.choices.copy(),
            "reason": reason
        }

    def get_match_result_for_league(self) -> Dict[str, Any]:
        """Get result formatted for MATCH_RESULT_REPORT to league manager."""
        winner_id, status, reason = self.determine_winner()

        # Calculate score (3 for win, 0 for loss, 1 for draw)
        if winner_id:
            loser_id = self.player_b_id if winner_id == self.player_a_id else self.player_a_id
            score = {winner_id: 3, loser_id: 0}
        else:
            score = {self.player_a_id: 1, self.player_b_id: 1}

        return {
            "winner": winner_id,
            "status": status,
            "score": score,
            "details": {
                "drawn_number": self.drawn_number,
                "choices": self.choices.copy()
            }
        }

    def technical_loss_for_player(self, player_id: str) -> Dict[str, Any]:
        """
        Award technical loss to a player (e.g., for timeout).

        Args:
            player_id: The player who gets the technical loss

        Returns:
            Game result dictionary
        """
        other_player = self.player_b_id if player_id == self.player_a_id else self.player_a_id

        self.winner_id = other_player
        self.status = "technical_loss"

        # Draw number if not already drawn
        if self.drawn_number is None:
            self.draw_number()

        return {
            "status": "TECHNICAL_LOSS",
            "winner_player_id": other_player,
            "drawn_number": self.drawn_number,
            "number_parity": self.get_parity(self.drawn_number),
            "choices": self.choices.copy(),
            "reason": f"{player_id} timed out or disconnected"
        }
