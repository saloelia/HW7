"""
Data repositories for managing runtime data.
Implements the Repository pattern for data access.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any


# Default paths
DEFAULT_DATA_ROOT = Path(__file__).parent.parent / "data"


class StandingsRepository:
    """Repository for league standings."""

    def __init__(self, league_id: str, data_root: Optional[Path] = None):
        """
        Initialize standings repository.

        Args:
            league_id: The league identifier
            data_root: Root directory for data files
        """
        self.league_id = league_id
        self.data_root = data_root or DEFAULT_DATA_ROOT
        self.path = self.data_root / "leagues" / league_id / "standings.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> Dict:
        """Load standings from JSON file."""
        if not self.path.exists():
            return {
                "schema_version": "1.0.0",
                "league_id": self.league_id,
                "version": 0,
                "rounds_completed": 0,
                "standings": [],
                "last_updated": datetime.utcnow().isoformat() + "Z"
            }
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, standings: Dict) -> None:
        """Save standings to JSON file."""
        standings["last_updated"] = datetime.utcnow().isoformat() + "Z"
        standings["version"] = standings.get("version", 0) + 1
        self.path.write_text(json.dumps(standings, indent=2, ensure_ascii=False), encoding="utf-8")

    def get_player_standing(self, player_id: str) -> Optional[Dict]:
        """Get standing for a specific player."""
        standings = self.load()
        for standing in standings.get("standings", []):
            if standing.get("player_id") == player_id:
                return standing
        return None

    def update_player(self, player_id: str, display_name: str, result: str, points: int) -> None:
        """
        Update a player's standings after a match.

        Args:
            player_id: The player's ID
            display_name: The player's display name
            result: 'WIN', 'LOSS', or 'DRAW'
            points: Points to add
        """
        standings = self.load()
        player_standings = standings.get("standings", [])

        # Find or create player entry
        player_entry = None
        for entry in player_standings:
            if entry.get("player_id") == player_id:
                player_entry = entry
                break

        if player_entry is None:
            player_entry = {
                "rank": len(player_standings) + 1,
                "player_id": player_id,
                "display_name": display_name,
                "played": 0,
                "wins": 0,
                "draws": 0,
                "losses": 0,
                "points": 0
            }
            player_standings.append(player_entry)

        # Update stats
        player_entry["played"] += 1
        player_entry["points"] += points
        if result == "WIN":
            player_entry["wins"] += 1
        elif result == "LOSS":
            player_entry["losses"] += 1
        elif result == "DRAW":
            player_entry["draws"] += 1

        # Sort by points (descending), then wins
        player_standings.sort(key=lambda x: (-x["points"], -x["wins"]))

        # Update ranks
        for i, entry in enumerate(player_standings):
            entry["rank"] = i + 1

        standings["standings"] = player_standings
        self.save(standings)

    def initialize_player(self, player_id: str, display_name: str) -> None:
        """Initialize a player in standings with zero values."""
        standings = self.load()
        player_standings = standings.get("standings", [])

        # Check if player already exists
        for entry in player_standings:
            if entry.get("player_id") == player_id:
                return

        player_standings.append({
            "rank": len(player_standings) + 1,
            "player_id": player_id,
            "display_name": display_name,
            "played": 0,
            "wins": 0,
            "draws": 0,
            "losses": 0,
            "points": 0
        })

        standings["standings"] = player_standings
        self.save(standings)


class RoundsRepository:
    """Repository for round history."""

    def __init__(self, league_id: str, data_root: Optional[Path] = None):
        """Initialize rounds repository."""
        self.league_id = league_id
        self.data_root = data_root or DEFAULT_DATA_ROOT
        self.path = self.data_root / "leagues" / league_id / "rounds.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> Dict:
        """Load rounds history."""
        if not self.path.exists():
            return {
                "schema_version": "1.0.0",
                "league_id": self.league_id,
                "total_rounds": 0,
                "rounds": [],
                "last_updated": datetime.utcnow().isoformat() + "Z"
            }
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, rounds_data: Dict) -> None:
        """Save rounds history."""
        rounds_data["last_updated"] = datetime.utcnow().isoformat() + "Z"
        self.path.write_text(json.dumps(rounds_data, indent=2, ensure_ascii=False), encoding="utf-8")

    def add_round(self, round_info: Dict) -> None:
        """Add a new round to history."""
        rounds_data = self.load()
        rounds_data["rounds"].append(round_info)
        rounds_data["total_rounds"] = len(rounds_data["rounds"])
        self.save(rounds_data)

    def update_round(self, round_id: int, updates: Dict) -> None:
        """Update an existing round."""
        rounds_data = self.load()
        for round_info in rounds_data["rounds"]:
            if round_info.get("round_id") == round_id:
                round_info.update(updates)
                break
        self.save(rounds_data)

    def get_round(self, round_id: int) -> Optional[Dict]:
        """Get information about a specific round."""
        rounds_data = self.load()
        for round_info in rounds_data["rounds"]:
            if round_info.get("round_id") == round_id:
                return round_info
        return None


class MatchRepository:
    """Repository for individual match data."""

    def __init__(self, league_id: str, data_root: Optional[Path] = None):
        """Initialize match repository."""
        self.league_id = league_id
        self.data_root = data_root or DEFAULT_DATA_ROOT
        self.matches_dir = self.data_root / "matches" / league_id
        self.matches_dir.mkdir(parents=True, exist_ok=True)

    def save_match(self, match_id: str, match_data: Dict) -> None:
        """Save match data."""
        match_data["last_updated"] = datetime.utcnow().isoformat() + "Z"
        path = self.matches_dir / f"{match_id}.json"
        path.write_text(json.dumps(match_data, indent=2, ensure_ascii=False), encoding="utf-8")

    def load_match(self, match_id: str) -> Optional[Dict]:
        """Load match data."""
        path = self.matches_dir / f"{match_id}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def list_matches(self) -> List[str]:
        """List all match IDs in the league."""
        return [p.stem for p in self.matches_dir.glob("*.json")]


class PlayerHistoryRepository:
    """Repository for player match history."""

    def __init__(self, player_id: str, data_root: Optional[Path] = None):
        """Initialize player history repository."""
        self.player_id = player_id
        self.data_root = data_root or DEFAULT_DATA_ROOT
        self.path = self.data_root / "players" / player_id / "history.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> Dict:
        """Load player history."""
        if not self.path.exists():
            return {
                "schema_version": "1.0.0",
                "player_id": self.player_id,
                "stats": {
                    "total_matches": 0,
                    "wins": 0,
                    "losses": 0,
                    "draws": 0
                },
                "matches": [],
                "opponent_history": {},
                "last_updated": datetime.utcnow().isoformat() + "Z"
            }
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, history: Dict) -> None:
        """Save player history."""
        history["last_updated"] = datetime.utcnow().isoformat() + "Z"
        self.path.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")

    def add_match(self, match_info: Dict) -> None:
        """
        Add a match to player history.

        Args:
            match_info: Dictionary containing:
                - match_id: str
                - opponent_id: str
                - result: 'WIN', 'LOSS', or 'DRAW'
                - my_choice: 'even' or 'odd'
                - opponent_choice: 'even' or 'odd'
                - drawn_number: int
        """
        history = self.load()

        # Update stats
        history["stats"]["total_matches"] += 1
        result = match_info.get("result", "")
        if result == "WIN":
            history["stats"]["wins"] += 1
        elif result == "LOSS":
            history["stats"]["losses"] += 1
        elif result == "DRAW":
            history["stats"]["draws"] += 1

        # Add to matches list
        history["matches"].append(match_info)

        # Update opponent history
        opponent_id = match_info.get("opponent_id", "")
        if opponent_id:
            if opponent_id not in history["opponent_history"]:
                history["opponent_history"][opponent_id] = {
                    "matches": 0,
                    "wins": 0,
                    "losses": 0,
                    "draws": 0,
                    "their_choices": []
                }

            opp_hist = history["opponent_history"][opponent_id]
            opp_hist["matches"] += 1
            if result == "WIN":
                opp_hist["wins"] += 1
            elif result == "LOSS":
                opp_hist["losses"] += 1
            elif result == "DRAW":
                opp_hist["draws"] += 1

            opponent_choice = match_info.get("opponent_choice", "")
            if opponent_choice:
                opp_hist["their_choices"].append(opponent_choice)

        self.save(history)

    def get_opponent_choices(self, opponent_id: str) -> List[str]:
        """Get list of choices made by a specific opponent."""
        history = self.load()
        opp_hist = history.get("opponent_history", {}).get(opponent_id, {})
        return opp_hist.get("their_choices", [])

    def get_stats(self) -> Dict:
        """Get player statistics."""
        history = self.load()
        return history.get("stats", {})
