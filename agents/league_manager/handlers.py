"""
Message handlers for League Manager agent.
Handles all incoming MCP messages according to league.v2 protocol.
"""

import sys
import uuid
import json
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List

# Add SHARED to path for league_sdk
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

from scheduler import generate_round_robin_schedule, calculate_total_rounds

# Try to import protocol constants from SDK
try:
    from league_sdk import (
        ErrorCodes as SDKErrorCodes,
        GameResultStatus,
        RegistrationStatus,
        MessageTypes,
    )
except ImportError:
    class SDKErrorCodes:
        TIMEOUT_ERROR = "E001"
        MISSING_REQUIRED_FIELD = "E003"
        PLAYER_NOT_REGISTERED = "E005"
        CONNECTION_ERROR = "E009"

    class GameResultStatus:
        WIN = "WIN"
        DRAW = "DRAW"
        TECHNICAL_LOSS = "TECHNICAL_LOSS"

    class RegistrationStatus:
        ACCEPTED = "ACCEPTED"
        REJECTED = "REJECTED"

    class MessageTypes:
        ROUND_ANNOUNCEMENT = "ROUND_ANNOUNCEMENT"
        ROUND_COMPLETED = "ROUND_COMPLETED"
        LEAGUE_STANDINGS_UPDATE = "LEAGUE_STANDINGS_UPDATE"
        LEAGUE_COMPLETED = "LEAGUE_COMPLETED"


class LeagueManagerHandlers:
    """
    Handles all incoming messages and manages league state.
    """

    def __init__(self, league_id: str):
        self.league_id = league_id

        # Registered agents
        self.referees: Dict[str, Dict[str, Any]] = {}  # referee_id -> referee_meta
        self.players: Dict[str, Dict[str, Any]] = {}   # player_id -> player_meta

        # League state
        self.status = "PENDING"  # PENDING, running, completed
        self.schedule: List[Dict[str, Any]] = []  # List of rounds
        self.current_round_index = 0
        self.current_round_results: Dict[str, Dict[str, Any]] = {}  # match_id -> result

        # Standings
        self.standings: Dict[str, Dict[str, Any]] = {}  # player_id -> stats

        # Match tracking
        self.total_matches_completed = 0

    def _get_timestamp(self) -> str:
        """Get current UTC timestamp in ISO-8601 format."""
        return datetime.utcnow().isoformat() + "Z"

    def _generate_auth_token(self, agent_id: str) -> str:
        """Generate an auth token for an agent."""
        return f"tok_{agent_id}_{uuid.uuid4().hex[:12]}"

    def _init_player_standing(self, player_id: str, display_name: str) -> None:
        """Initialize standings entry for a player."""
        self.standings[player_id] = {
            "player_id": player_id,
            "display_name": display_name,
            "played": 0,
            "wins": 0,
            "draws": 0,
            "losses": 0,
            "points": 0
        }

    def _update_standings(self, winner_id: Optional[str], player_a: str, player_b: str,
                          status: str) -> None:
        """Update standings based on match result."""
        # Update played count
        self.standings[player_a]["played"] += 1
        self.standings[player_b]["played"] += 1

        if status == GameResultStatus.DRAW:
            # Both get 1 point
            self.standings[player_a]["draws"] += 1
            self.standings[player_b]["draws"] += 1
            self.standings[player_a]["points"] += 1
            self.standings[player_b]["points"] += 1
        elif winner_id:
            # Winner gets 3 points
            loser_id = player_b if winner_id == player_a else player_a
            self.standings[winner_id]["wins"] += 1
            self.standings[winner_id]["points"] += 3
            self.standings[loser_id]["losses"] += 1

    def _get_sorted_standings(self) -> List[Dict[str, Any]]:
        """Get standings sorted by points (descending), then wins."""
        standings_list = list(self.standings.values())
        standings_list.sort(key=lambda x: (-x["points"], -x["wins"], x["player_id"]))

        # Add rank
        for i, standing in enumerate(standings_list):
            standing["rank"] = i + 1

        return standings_list

    def _send_message(self, endpoint: str, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Send a message to an endpoint and return the response."""
        request_data = {
            "jsonrpc": "2.0",
            "method": "handle_message",
            "params": message,
            "id": uuid.uuid4().hex[:8]
        }

        try:
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(request_data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as e:
            print(f"[ERROR] Failed to send to {endpoint}: {e}")
            return None

    def handle_referee_register(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle REFEREE_REGISTER_REQUEST from referee.

        Expected params:
            - protocol: str
            - message_type: "REFEREE_REGISTER_REQUEST"
            - sender: str (e.g., "referee:REF01")
            - timestamp: str
            - conversation_id: str
            - referee_meta: dict with display_name, version, game_types, contact_endpoint

        Returns:
            REFEREE_REGISTER_RESPONSE
        """
        conversation_id = params.get("conversation_id", "")
        sender = params.get("sender", "")
        referee_meta = params.get("referee_meta", {})

        # Extract referee ID from sender (referee:REF01 -> REF01)
        referee_id = sender.replace("referee:", "") if sender.startswith("referee:") else sender

        # Check if already registered
        if referee_id in self.referees:
            return {
                "protocol": "league.v2",
                "message_type": "REFEREE_REGISTER_RESPONSE",
                "sender": "league_manager",
                "timestamp": self._get_timestamp(),
                "conversation_id": conversation_id,
                "status": RegistrationStatus.ACCEPTED,
                "referee_id": referee_id,
                "auth_token": self.referees[referee_id].get("auth_token", ""),
                "reason": "Already registered"
            }

        # Register the referee
        auth_token = self._generate_auth_token(referee_id)
        self.referees[referee_id] = {
            **referee_meta,
            "referee_id": referee_id,
            "auth_token": auth_token,
            "registered_at": self._get_timestamp()
        }

        print(f"[INFO] Referee registered: {referee_id} at {referee_meta.get('contact_endpoint', 'unknown')}")

        return {
            "protocol": "league.v2",
            "message_type": "REFEREE_REGISTER_RESPONSE",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "status": RegistrationStatus.ACCEPTED,
            "referee_id": referee_id,
            "auth_token": auth_token,
            "reason": None
        }

    def handle_player_register(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle LEAGUE_REGISTER_REQUEST from player.

        Expected params:
            - protocol: str
            - message_type: "LEAGUE_REGISTER_REQUEST"
            - sender: str (e.g., "player:P01")
            - timestamp: str
            - conversation_id: str
            - player_meta: dict with display_name, version, game_types, contact_endpoint

        Returns:
            LEAGUE_REGISTER_RESPONSE
        """
        conversation_id = params.get("conversation_id", "")
        sender = params.get("sender", "")
        player_meta = params.get("player_meta", {})

        # Extract player ID from sender (player:P01 -> P01)
        player_id = sender.replace("player:", "") if sender.startswith("player:") else sender

        # Check if already registered
        if player_id in self.players:
            return {
                "protocol": "league.v2",
                "message_type": "LEAGUE_REGISTER_RESPONSE",
                "sender": "league_manager",
                "timestamp": self._get_timestamp(),
                "conversation_id": conversation_id,
                "status": RegistrationStatus.ACCEPTED,
                "player_id": player_id,
                "league_id": self.league_id,
                "auth_token": self.players[player_id].get("auth_token", ""),
                "reason": "Already registered"
            }

        # Register the player
        auth_token = self._generate_auth_token(player_id)
        display_name = player_meta.get("display_name", f"Player {player_id}")

        self.players[player_id] = {
            **player_meta,
            "player_id": player_id,
            "display_name": display_name,
            "auth_token": auth_token,
            "registered_at": self._get_timestamp()
        }

        # Initialize standings
        self._init_player_standing(player_id, display_name)

        print(f"[INFO] Player registered: {player_id} ({display_name}) at {player_meta.get('contact_endpoint', 'unknown')}")

        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_REGISTER_RESPONSE",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "status": RegistrationStatus.ACCEPTED,
            "player_id": player_id,
            "league_id": self.league_id,
            "auth_token": auth_token,
            "reason": None
        }

    def handle_start_league(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle START_LEAGUE from launcher.

        Expected params:
            - protocol: str
            - message_type: "START_LEAGUE"
            - sender: str
            - timestamp: str
            - conversation_id: str
            - league_id: str

        Returns:
            LEAGUE_STATUS response
        """
        conversation_id = params.get("conversation_id", "")

        # Check minimum requirements
        if len(self.players) < 2:
            return {
                "protocol": "league.v2",
                "message_type": "LEAGUE_STATUS",
                "sender": "league_manager",
                "timestamp": self._get_timestamp(),
                "conversation_id": conversation_id,
                "league_id": self.league_id,
                "status": "error",
                "error": f"Need at least 2 players, have {len(self.players)}",
                "current_round": 0,
                "total_rounds": 0,
                "matches_completed": 0
            }

        if len(self.referees) < 1:
            return {
                "protocol": "league.v2",
                "message_type": "LEAGUE_STATUS",
                "sender": "league_manager",
                "timestamp": self._get_timestamp(),
                "conversation_id": conversation_id,
                "league_id": self.league_id,
                "status": "error",
                "error": f"Need at least 1 referee, have {len(self.referees)}",
                "current_round": 0,
                "total_rounds": 0,
                "matches_completed": 0
            }

        # Generate schedule
        player_ids = list(self.players.keys())
        referee_endpoints = [r["contact_endpoint"] for r in self.referees.values()]

        self.schedule = generate_round_robin_schedule(player_ids, referee_endpoints)
        self.status = "running"
        self.current_round_index = 0

        total_rounds = len(self.schedule)
        total_matches = sum(len(r["matches"]) for r in self.schedule)

        print(f"[INFO] League started: {len(self.players)} players, {len(self.referees)} referees")
        print(f"[INFO] Schedule: {total_rounds} rounds, {total_matches} total matches")

        # Start the first round
        self._start_round()

        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_STATUS",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "league_id": self.league_id,
            "status": self.status,
            "current_round": self.schedule[0]["round_id"] if self.schedule else 0,
            "total_rounds": total_rounds,
            "matches_completed": 0
        }

    def _start_round(self) -> None:
        """Start the current round by sending announcements and match assignments."""
        if self.current_round_index >= len(self.schedule):
            return

        current_round = self.schedule[self.current_round_index]
        round_id = current_round["round_id"]
        matches = current_round["matches"]

        self.current_round_results = {}

        print(f"\n[INFO] Starting Round {round_id}")

        # Send ROUND_ANNOUNCEMENT to all players
        announcement = {
            "protocol": "league.v2",
            "message_type": "ROUND_ANNOUNCEMENT",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": f"conv-round{round_id}-announcement",
            "league_id": self.league_id,
            "round_id": round_id,
            "matches": matches
        }

        for player_id, player_info in self.players.items():
            endpoint = player_info.get("contact_endpoint")
            if endpoint:
                self._send_message(endpoint, announcement)

        # Assign matches to referees
        for match in matches:
            referee_endpoint = match["referee_endpoint"]

            # Find referee ID for this endpoint
            referee_id = None
            for rid, rinfo in self.referees.items():
                if rinfo.get("contact_endpoint") == referee_endpoint:
                    referee_id = rid
                    break

            match_assignment = {
                "protocol": "league.v2",
                "message_type": "MATCH_ASSIGNMENT",
                "sender": "league_manager",
                "timestamp": self._get_timestamp(),
                "conversation_id": f"conv-{match['match_id']}-assign",
                "league_id": self.league_id,
                "round_id": round_id,
                "match": match,
                "player_endpoints": {
                    match["player_A_id"]: self.players.get(match["player_A_id"], {}).get("contact_endpoint", ""),
                    match["player_B_id"]: self.players.get(match["player_B_id"], {}).get("contact_endpoint", "")
                }
            }

            print(f"[INFO] Assigning match {match['match_id']}: {match['player_A_id']} vs {match['player_B_id']} to referee at {referee_endpoint}")
            self._send_message(referee_endpoint, match_assignment)

    def handle_match_result_report(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle MATCH_RESULT_REPORT from referee.

        Expected params:
            - protocol: str
            - message_type: "MATCH_RESULT_REPORT"
            - sender: str
            - timestamp: str
            - conversation_id: str
            - league_id: str
            - round_id: int
            - match_id: str
            - game_type: str
            - result: dict with winner, score, details

        Returns:
            MATCH_RESULT_ACK
        """
        conversation_id = params.get("conversation_id", "")
        match_id = params.get("match_id", "")
        round_id = params.get("round_id", 0)
        result = params.get("result", {})

        # Store result
        self.current_round_results[match_id] = {
            "match_id": match_id,
            "round_id": round_id,
            "result": result
        }

        # Find the match info
        player_a = None
        player_b = None
        for round_info in self.schedule:
            for match in round_info["matches"]:
                if match["match_id"] == match_id:
                    player_a = match["player_A_id"]
                    player_b = match["player_B_id"]
                    break

        # Update standings
        winner_id = result.get("winner")
        status = result.get("status", GameResultStatus.WIN if winner_id else GameResultStatus.DRAW)

        if player_a and player_b:
            self._update_standings(winner_id, player_a, player_b, status)

        self.total_matches_completed += 1

        print(f"[INFO] Match {match_id} completed: winner={winner_id or 'DRAW'}")

        # Check if round is complete
        current_round = self.schedule[self.current_round_index]
        if len(self.current_round_results) >= len(current_round["matches"]):
            self._complete_round()

        return {
            "protocol": "league.v2",
            "message_type": "MATCH_RESULT_ACK",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "match_id": match_id,
            "status": "recorded"
        }

    def _complete_round(self) -> None:
        """Handle round completion."""
        current_round = self.schedule[self.current_round_index]
        round_id = current_round["round_id"]

        print(f"\n[INFO] Round {round_id} completed!")

        # Calculate summary
        wins = sum(1 for r in self.current_round_results.values()
                   if r["result"].get("winner"))
        draws = len(self.current_round_results) - wins
        tech_losses = sum(1 for r in self.current_round_results.values()
                         if r["result"].get("status") == GameResultStatus.TECHNICAL_LOSS)

        # Send ROUND_COMPLETED to all players
        has_next_round = self.current_round_index + 1 < len(self.schedule)
        next_round_id = self.schedule[self.current_round_index + 1]["round_id"] if has_next_round else None

        round_completed = {
            "protocol": "league.v2",
            "message_type": "ROUND_COMPLETED",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": f"conv-round{round_id}-complete",
            "league_id": self.league_id,
            "round_id": round_id,
            "matches_completed": len(self.current_round_results),
            "next_round_id": next_round_id,
            "summary": {
                "total_matches": len(self.current_round_results),
                "wins": wins,
                "draws": draws,
                "technical_losses": tech_losses
            }
        }

        for player_id, player_info in self.players.items():
            endpoint = player_info.get("contact_endpoint")
            if endpoint:
                self._send_message(endpoint, round_completed)

        # Send standings update
        self._send_standings_update(round_id)

        # Move to next round or complete league
        self.current_round_index += 1

        if self.current_round_index < len(self.schedule):
            self._start_round()
        else:
            self._complete_league()

    def _send_standings_update(self, round_id: int) -> None:
        """Send standings update to all players."""
        standings = self._get_sorted_standings()

        update = {
            "protocol": "league.v2",
            "message_type": "LEAGUE_STANDINGS_UPDATE",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": f"conv-standings-update-r{round_id}",
            "league_id": self.league_id,
            "round_id": round_id,
            "standings": standings
        }

        print(f"\n[INFO] Current Standings after Round {round_id}:")
        for s in standings:
            print(f"  {s['rank']}. {s['display_name']} ({s['player_id']}): {s['points']} pts (W:{s['wins']} D:{s['draws']} L:{s['losses']})")

        for player_id, player_info in self.players.items():
            endpoint = player_info.get("contact_endpoint")
            if endpoint:
                self._send_message(endpoint, update)

    def _complete_league(self) -> None:
        """Handle league completion."""
        self.status = "completed"
        standings = self._get_sorted_standings()
        champion = standings[0] if standings else None

        print(f"\n{'='*60}")
        print(f"[INFO] LEAGUE COMPLETED!")
        print(f"[INFO] Champion: {champion['display_name']} ({champion['player_id']}) with {champion['points']} points!")
        print(f"{'='*60}")

        total_rounds = len(self.schedule)
        total_matches = sum(len(r["matches"]) for r in self.schedule)

        league_completed = {
            "protocol": "league.v2",
            "message_type": "LEAGUE_COMPLETED",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": "conv-league-complete",
            "league_id": self.league_id,
            "total_rounds": total_rounds,
            "total_matches": total_matches,
            "champion": {
                "player_id": champion["player_id"],
                "display_name": champion["display_name"],
                "points": champion["points"]
            } if champion else None,
            "final_standings": [
                {"rank": s["rank"], "player_id": s["player_id"], "points": s["points"]}
                for s in standings
            ]
        }

        # Notify all players
        for player_id, player_info in self.players.items():
            endpoint = player_info.get("contact_endpoint")
            if endpoint:
                self._send_message(endpoint, league_completed)

        # Notify all referees
        for referee_id, referee_info in self.referees.items():
            endpoint = referee_info.get("contact_endpoint")
            if endpoint:
                self._send_message(endpoint, league_completed)

    def handle_league_query(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle LEAGUE_QUERY from player/referee.

        Expected params:
            - protocol: str
            - message_type: "LEAGUE_QUERY"
            - sender: str
            - timestamp: str
            - conversation_id: str
            - query_type: str (GET_NEXT_MATCH, GET_STANDINGS, GET_PLAYER_STATS)
            - query_params: dict (optional)

        Returns:
            LEAGUE_QUERY_RESPONSE
        """
        conversation_id = params.get("conversation_id", "")
        query_type = params.get("query_type", "")
        query_params = params.get("query_params", {})

        data = None
        success = True

        if query_type == "GET_STANDINGS":
            data = {"standings": self._get_sorted_standings()}

        elif query_type == "GET_NEXT_MATCH":
            player_id = query_params.get("player_id", "")
            # Find next match for this player
            next_match = None
            for i in range(self.current_round_index, len(self.schedule)):
                round_info = self.schedule[i]
                for match in round_info["matches"]:
                    if match["player_A_id"] == player_id or match["player_B_id"] == player_id:
                        opponent = match["player_B_id"] if match["player_A_id"] == player_id else match["player_A_id"]
                        next_match = {
                            "match_id": match["match_id"],
                            "round_id": round_info["round_id"],
                            "opponent_id": opponent,
                            "referee_endpoint": match["referee_endpoint"]
                        }
                        break
                if next_match:
                    break
            data = {"next_match": next_match}

        elif query_type == "GET_PLAYER_STATS":
            player_id = query_params.get("player_id", "")
            if player_id in self.standings:
                data = {"player_stats": self.standings[player_id]}
            else:
                success = False
                data = {"error": "Player not found"}

        else:
            success = False
            data = {"error": f"Unknown query type: {query_type}"}

        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_QUERY_RESPONSE",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "query_type": query_type,
            "success": success,
            "data": data
        }

    def handle_message(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Route incoming message to appropriate handler.

        Args:
            method: The JSON-RPC method name
            params: The message parameters

        Returns:
            Response dictionary
        """
        message_type = params.get("message_type", "")

        handlers = {
            "register_referee": self.handle_referee_register,
            "register_player": self.handle_player_register,
            "start_league": self.handle_start_league,
            "report_match_result": self.handle_match_result_report,
            "league_query": self.handle_league_query,
        }

        # Also handle by message_type
        type_handlers = {
            "REFEREE_REGISTER_REQUEST": self.handle_referee_register,
            "LEAGUE_REGISTER_REQUEST": self.handle_player_register,
            "START_LEAGUE": self.handle_start_league,
            "MATCH_RESULT_REPORT": self.handle_match_result_report,
            "LEAGUE_QUERY": self.handle_league_query,
        }

        handler = handlers.get(method) or type_handlers.get(message_type)

        if handler:
            return handler(params)

        # Unknown message
        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_ERROR",
            "sender": "league_manager",
            "timestamp": self._get_timestamp(),
            "conversation_id": params.get("conversation_id", ""),
            "error_code": "E099",
            "error_description": f"Unknown method: {method} or message_type: {message_type}"
        }

    def get_state(self) -> Dict[str, Any]:
        """Get current league state for status queries."""
        return {
            "league_id": self.league_id,
            "status": self.status,
            "registered_players": len(self.players),
            "registered_referees": len(self.referees),
            "current_round": self.current_round_index + 1 if self.schedule else 0,
            "total_rounds": len(self.schedule),
            "matches_completed": self.total_matches_completed,
            "standings": self._get_sorted_standings()
        }
