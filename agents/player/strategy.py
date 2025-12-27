"""
Smart strategy for Even/Odd game.
Uses opponent history and pattern detection to make informed decisions.
"""

import random
from typing import List, Dict, Optional
from collections import Counter


class SmartStrategy:
    """
    Intelligent strategy for choosing even/odd.

    Features:
    - Tracks opponent choice history
    - Detects patterns (alternating, streaks, bias)
    - Adapts based on detected patterns
    - Falls back to weighted random if no pattern found
    """

    def __init__(self):
        """Initialize the strategy."""
        self.opponent_histories: Dict[str, List[str]] = {}
        self.my_history: List[str] = []
        self.last_results: List[str] = []  # WIN, LOSS, DRAW

    def record_opponent_choice(self, opponent_id: str, choice: str) -> None:
        """
        Record an opponent's choice for future analysis.

        Args:
            opponent_id: The opponent's player ID
            choice: The choice made ('even' or 'odd')
        """
        if opponent_id not in self.opponent_histories:
            self.opponent_histories[opponent_id] = []
        self.opponent_histories[opponent_id].append(choice)

    def record_my_choice(self, choice: str) -> None:
        """Record my own choice."""
        self.my_history.append(choice)

    def record_result(self, result: str) -> None:
        """Record a game result."""
        self.last_results.append(result)
        # Keep only last 20 results
        if len(self.last_results) > 20:
            self.last_results.pop(0)

    def get_opponent_history(self, opponent_id: str) -> List[str]:
        """Get the choice history for a specific opponent."""
        return self.opponent_histories.get(opponent_id, [])

    def _detect_bias(self, choices: List[str]) -> Optional[str]:
        """
        Detect if opponent has a bias toward even or odd.

        Returns the biased choice if bias > 60%, else None.
        """
        if len(choices) < 3:
            return None

        counter = Counter(choices)
        total = len(choices)

        even_ratio = counter.get("even", 0) / total
        odd_ratio = counter.get("odd", 0) / total

        # If opponent strongly favors one choice, counter it
        if even_ratio > 0.6:
            return "even"  # They favor even, we should too (to match numbers)
        elif odd_ratio > 0.6:
            return "odd"

        return None

    def _detect_alternating_pattern(self, choices: List[str]) -> Optional[str]:
        """
        Detect if opponent alternates between choices.

        Returns the predicted next choice if pattern detected.
        """
        if len(choices) < 4:
            return None

        # Check last 6 choices for alternating pattern
        recent = choices[-6:] if len(choices) >= 6 else choices

        alternating = True
        for i in range(1, len(recent)):
            if recent[i] == recent[i - 1]:
                alternating = False
                break

        if alternating and len(recent) >= 4:
            # Predict next choice (opposite of last)
            return "odd" if recent[-1] == "even" else "even"

        return None

    def _detect_streak(self, choices: List[str]) -> Optional[str]:
        """
        Detect if opponent is on a streak of same choices.

        If they've made the same choice 3+ times, they might continue or switch.
        """
        if len(choices) < 3:
            return None

        recent = choices[-5:]

        # Check for streak of same choice
        if len(set(recent[-3:])) == 1:
            streak_choice = recent[-1]
            # After a long streak, many players switch
            # But if streak is very long, they might continue
            if len(recent) >= 4 and len(set(recent[-4:])) == 1:
                # Very long streak - they might continue
                return streak_choice
            else:
                # Moderate streak - expect switch
                return "odd" if streak_choice == "even" else "even"

        return None

    def _analyze_recent_pattern(self, choices: List[str]) -> Optional[str]:
        """
        Analyze recent choices for any detectable pattern.
        """
        if len(choices) < 2:
            return None

        # Look at last choice repetition tendency
        recent = choices[-10:] if len(choices) >= 10 else choices

        # Count transitions
        same_count = 0
        diff_count = 0
        for i in range(1, len(recent)):
            if recent[i] == recent[i - 1]:
                same_count += 1
            else:
                diff_count += 1

        if same_count > diff_count * 2:
            # They tend to repeat - predict same as last
            return recent[-1]
        elif diff_count > same_count * 2:
            # They tend to switch - predict opposite of last
            return "odd" if recent[-1] == "even" else "even"

        return None

    def choose(self, opponent_id: str, context: Optional[Dict] = None) -> str:
        """
        Choose 'even' or 'odd' using smart strategy.

        Args:
            opponent_id: The opponent's player ID
            context: Optional context with standings, round info, etc.

        Returns:
            'even' or 'odd'
        """
        opponent_history = self.get_opponent_history(opponent_id)

        # If we have history with this opponent, analyze it
        if opponent_history:
            # Try different pattern detection methods

            # 1. Check for alternating pattern
            prediction = self._detect_alternating_pattern(opponent_history)
            if prediction:
                # If they alternate, match their predicted choice
                choice = prediction
                self.record_my_choice(choice)
                return choice

            # 2. Check for streak
            prediction = self._detect_streak(opponent_history)
            if prediction:
                choice = prediction
                self.record_my_choice(choice)
                return choice

            # 3. Check for bias
            bias = self._detect_bias(opponent_history)
            if bias:
                # If they're biased, match their bias
                # (same parity = same chance of winning)
                choice = bias
                self.record_my_choice(choice)
                return choice

            # 4. Analyze recent pattern
            prediction = self._analyze_recent_pattern(opponent_history)
            if prediction:
                choice = prediction
                self.record_my_choice(choice)
                return choice

        # No pattern detected or no history - use weighted random
        # Slight bias toward even (50% vs 50% is truly random)
        choice = self._weighted_random()
        self.record_my_choice(choice)
        return choice

    def _weighted_random(self) -> str:
        """
        Make a weighted random choice.

        Uses recent results to slightly adjust probability.
        """
        # Base probability
        even_weight = 0.5

        # Adjust based on recent results with our choices
        if len(self.my_history) >= 3 and len(self.last_results) >= 3:
            recent_choices = self.my_history[-5:]
            recent_results = self.last_results[-5:]

            # If we've been losing with one choice, try the other
            even_wins = sum(1 for c, r in zip(recent_choices, recent_results)
                          if c == "even" and r == "WIN")
            odd_wins = sum(1 for c, r in zip(recent_choices, recent_results)
                         if c == "odd" and r == "WIN")
            even_plays = sum(1 for c in recent_choices if c == "even")
            odd_plays = sum(1 for c in recent_choices if c == "odd")

            if even_plays > 0 and odd_plays > 0:
                even_rate = even_wins / even_plays if even_plays > 0 else 0.5
                odd_rate = odd_wins / odd_plays if odd_plays > 0 else 0.5

                # Slightly favor the more successful choice
                if even_rate > odd_rate:
                    even_weight = 0.55
                elif odd_rate > even_rate:
                    even_weight = 0.45

        return "even" if random.random() < even_weight else "odd"

    def update_from_match_result(self, opponent_id: str, my_choice: str,
                                  opponent_choice: str, result: str) -> None:
        """
        Update strategy state after a match.

        Args:
            opponent_id: The opponent's player ID
            my_choice: The choice we made
            opponent_choice: The choice opponent made
            result: 'WIN', 'LOSS', or 'DRAW'
        """
        self.record_opponent_choice(opponent_id, opponent_choice)
        self.record_result(result)


# Global strategy instance (per player process)
_strategy_instance: Optional[SmartStrategy] = None


def get_strategy() -> SmartStrategy:
    """Get or create the global strategy instance."""
    global _strategy_instance
    if _strategy_instance is None:
        _strategy_instance = SmartStrategy()
    return _strategy_instance
