"""
Message handlers for Referee agent.
Handles all incoming MCP messages and manages game flow.
"""

import sys
import uuid
import json
import urllib.request
import urllib.error
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List

# Add SHARED to path for league_sdk
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

from game_logic import EvenOddGame

# Protocol constants
GAME_JOIN_ACK_TIMEOUT = 5  # seconds
CHOOSE_PARITY_TIMEOUT = 30  # seconds


class RefereeHandlers:
    """
    Handles all incoming messages and manages game flow for the referee.
    """

    def __init__(self, referee_id: str, display_name: str, league_manager_url: str):
        self.referee_id = referee_id
        self.display_name = display_name
        self.league_manager_url = league_manager_url
        self.auth_token: Optional[str] = None

        # Active matches
        self.active_matches: Dict[str, Dict[str, Any]] = {}  # match_id -> match state
        self.games: Dict[str, EvenOddGame] = {}  # match_id -> game instance

        # Player endpoints (received from league manager)
        self.player_endpoints: Dict[str, str] = {}  # player_id -> endpoint

    def set_auth_token(self, token: str) -> None:
        """Set auth token after registration."""
        self.auth_token = token

    def _get_timestamp(self) -> str:
        """Get current UTC timestamp in ISO-8601 format."""
        return datetime.utcnow().isoformat() + "Z"

    def _send_message(self, endpoint: str, message: Dict[str, Any],
                      timeout: int = 10) -> Optional[Dict[str, Any]]:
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
            with urllib.request.urlopen(req, timeout=timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
                return result.get("result", result)
        except urllib.error.URLError as e:
            print(f"[ERROR] Connection to {endpoint} failed: {e}")
            return None
        except Exception as e:
            print(f"[ERROR] Failed to send to {endpoint}: {e}")
            return None

    def handle_match_assignment(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle MATCH_ASSIGNMENT from league manager.

        Expected params:
            - protocol: str
            - message_type: "MATCH_ASSIGNMENT"
            - sender: str
            - timestamp: str
            - conversation_id: str
            - league_id: str
            - round_id: int
            - match: dict with match_id, game_type, player_A_id, player_B_id
            - player_endpoints: dict {player_id: endpoint}

        Returns:
            Acknowledgment and starts the match
        """
        conversation_id = params.get("conversation_id", "")
        league_id = params.get("league_id", "")
        round_id = params.get("round_id", 0)
        match_info = params.get("match", {})
        player_endpoints = params.get("player_endpoints", {})

        match_id = match_info.get("match_id", "")
        player_a = match_info.get("player_A_id", "")
        player_b = match_info.get("player_B_id", "")

        # Store player endpoints
        self.player_endpoints.update(player_endpoints)

        # Create match state
        self.active_matches[match_id] = {
            "match_id": match_id,
            "league_id": league_id,
            "round_id": round_id,
            "player_a": player_a,
            "player_b": player_b,
            "conversation_id": f"conv-{match_id}-{uuid.uuid4().hex[:6]}",
            "status": "pending",
            "joined_players": set(),
            "choices_received": set()
        }

        # Create game instance
        self.games[match_id] = EvenOddGame(match_id, player_a, player_b)

        print(f"[INFO] Match assigned: {match_id} - {player_a} vs {player_b}")

        # Start the match in background thread
        threading.Thread(
            target=self._run_match,
            args=(match_id, league_id, round_id),
            daemon=True
        ).start()

        return {
            "protocol": "league.v2",
            "message_type": "MATCH_ASSIGNMENT_ACK",
            "sender": f"referee:{self.referee_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "match_id": match_id,
            "acknowledged": True
        }

    def _run_match(self, match_id: str, league_id: str, round_id: int) -> None:
        """Run a complete match flow."""
        match_state = self.active_matches.get(match_id)
        if not match_state:
            return

        game = self.games.get(match_id)
        if not game:
            return

        player_a = match_state["player_a"]
        player_b = match_state["player_b"]
        conv_id = match_state["conversation_id"]

        print(f"\n[MATCH {match_id}] Starting match: {player_a} vs {player_b}")

        # Step 1: Send GAME_INVITATION to both players
        joined = self._send_game_invitations(match_id, league_id, round_id, conv_id)

        if len(joined) < 2:
            # Not all players joined - technical loss for missing player(s)
            missing = {player_a, player_b} - joined
            for player_id in missing:
                print(f"[MATCH {match_id}] Player {player_id} failed to join - technical loss")

            # Award win to joined player if any
            if len(joined) == 1:
                winner = list(joined)[0]
                loser = (player_a if winner == player_b else player_b)
                game_result = game.technical_loss_for_player(loser)
            else:
                game_result = game.technical_loss_for_player(player_a)  # Both failed

            self._send_game_over(match_id, conv_id, game_result)
            self._report_match_result(match_id, league_id, round_id, conv_id, game)
            return

        # Step 2: Send CHOOSE_PARITY_CALL to both players
        match_state["status"] = "choosing"
        choices_received = self._collect_parity_choices(match_id, conv_id, round_id)

        # Step 3: Determine winner
        game_result = game.get_game_result()
        print(f"[MATCH {match_id}] Result: {game_result['status']} - Winner: {game_result['winner_player_id'] or 'DRAW'}")
        print(f"[MATCH {match_id}] Number: {game_result['drawn_number']} ({game_result['number_parity']})")
        print(f"[MATCH {match_id}] Choices: {game_result['choices']}")

        # Step 4: Send GAME_OVER to both players
        self._send_game_over(match_id, conv_id, game_result)

        # Step 5: Report result to league manager
        self._report_match_result(match_id, league_id, round_id, conv_id, game)

        # Cleanup
        match_state["status"] = "completed"
        print(f"[MATCH {match_id}] Match completed\n")

    def _send_game_invitations(self, match_id: str, league_id: str, round_id: int,
                                conv_id: str) -> set:
        """Send GAME_INVITATION to both players and wait for responses."""
        match_state = self.active_matches[match_id]
        player_a = match_state["player_a"]
        player_b = match_state["player_b"]

        joined = set()

        # Send invitation to both players
        for player_id, role in [(player_a, "PLAYER_A"), (player_b, "PLAYER_B")]:
            opponent_id = player_b if player_id == player_a else player_a
            endpoint = self.player_endpoints.get(player_id)

            if not endpoint:
                print(f"[MATCH {match_id}] No endpoint for {player_id}")
                continue

            invitation = {
                "protocol": "league.v2",
                "message_type": "GAME_INVITATION",
                "sender": f"referee:{self.referee_id}",
                "timestamp": self._get_timestamp(),
                "conversation_id": conv_id,
                "league_id": league_id,
                "round_id": round_id,
                "match_id": match_id,
                "game_type": "even_odd",
                "role_in_match": role,
                "opponent_id": opponent_id
            }

            print(f"[MATCH {match_id}] Sending invitation to {player_id}")
            response = self._send_message(endpoint, invitation, timeout=GAME_JOIN_ACK_TIMEOUT)

            if response and response.get("message_type") == "GAME_JOIN_ACK":
                if response.get("accept", False):
                    joined.add(player_id)
                    match_state["joined_players"].add(player_id)
                    print(f"[MATCH {match_id}] {player_id} joined")
                else:
                    print(f"[MATCH {match_id}] {player_id} declined")
            else:
                print(f"[MATCH {match_id}] {player_id} failed to respond to invitation")

        return joined

    def _collect_parity_choices(self, match_id: str, conv_id: str, round_id: int) -> set:
        """Send CHOOSE_PARITY_CALL to both players and collect responses."""
        match_state = self.active_matches[match_id]
        game = self.games[match_id]
        player_a = match_state["player_a"]
        player_b = match_state["player_b"]

        choices_received = set()
        deadline = (datetime.utcnow() + timedelta(seconds=CHOOSE_PARITY_TIMEOUT)).isoformat() + "Z"

        # Send parity call to both players
        for player_id in [player_a, player_b]:
            opponent_id = player_b if player_id == player_a else player_a
            endpoint = self.player_endpoints.get(player_id)

            if not endpoint:
                continue

            parity_call = {
                "protocol": "league.v2",
                "message_type": "CHOOSE_PARITY_CALL",
                "sender": f"referee:{self.referee_id}",
                "timestamp": self._get_timestamp(),
                "conversation_id": conv_id,
                "match_id": match_id,
                "player_id": player_id,
                "game_type": "even_odd",
                "context": {
                    "opponent_id": opponent_id,
                    "round_id": round_id,
                    "your_standings": {
                        "wins": 0,
                        "losses": 0,
                        "draws": 0
                    }
                },
                "deadline": deadline
            }

            print(f"[MATCH {match_id}] Requesting parity choice from {player_id}")
            response = self._send_message(endpoint, parity_call, timeout=CHOOSE_PARITY_TIMEOUT)

            if response and response.get("message_type") == "CHOOSE_PARITY_RESPONSE":
                choice = response.get("parity_choice", "")
                if game.set_choice(player_id, choice):
                    choices_received.add(player_id)
                    match_state["choices_received"].add(player_id)
                    print(f"[MATCH {match_id}] {player_id} chose: {choice}")
                else:
                    print(f"[MATCH {match_id}] {player_id} made invalid choice: {choice}")
            else:
                print(f"[MATCH {match_id}] {player_id} failed to respond with parity choice")

        return choices_received

    def _send_game_over(self, match_id: str, conv_id: str, game_result: Dict[str, Any]) -> None:
        """Send GAME_OVER to both players."""
        match_state = self.active_matches[match_id]
        player_a = match_state["player_a"]
        player_b = match_state["player_b"]

        game_over = {
            "protocol": "league.v2",
            "message_type": "GAME_OVER",
            "sender": f"referee:{self.referee_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conv_id,
            "match_id": match_id,
            "game_type": "even_odd",
            "game_result": game_result
        }

        for player_id in [player_a, player_b]:
            endpoint = self.player_endpoints.get(player_id)
            if endpoint:
                self._send_message(endpoint, game_over)

    def _report_match_result(self, match_id: str, league_id: str, round_id: int,
                              conv_id: str, game: EvenOddGame) -> None:
        """Send MATCH_RESULT_REPORT to league manager."""
        result = game.get_match_result_for_league()

        report = {
            "protocol": "league.v2",
            "message_type": "MATCH_RESULT_REPORT",
            "sender": f"referee:{self.referee_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conv_id,
            "league_id": league_id,
            "round_id": round_id,
            "match_id": match_id,
            "game_type": "even_odd",
            "result": result
        }

        print(f"[MATCH {match_id}] Reporting result to league manager")
        response = self._send_message(self.league_manager_url, report)

        if response and response.get("message_type") == "MATCH_RESULT_ACK":
            print(f"[MATCH {match_id}] Result recorded by league manager")
        else:
            print(f"[MATCH {match_id}] Failed to record result with league manager")

    def handle_league_completed(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle LEAGUE_COMPLETED notification from league manager."""
        conversation_id = params.get("conversation_id", "")
        league_id = params.get("league_id", "")

        print(f"\n[INFO] League {league_id} completed!")

        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_COMPLETED_ACK",
            "sender": f"referee:{self.referee_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "referee_id": self.referee_id,
            "acknowledged": True
        }

    def handle_message(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Route incoming message to appropriate handler.
        """
        message_type = params.get("message_type", "")

        handlers = {
            "assign_match": self.handle_match_assignment,
        }

        type_handlers = {
            "MATCH_ASSIGNMENT": self.handle_match_assignment,
            "LEAGUE_COMPLETED": self.handle_league_completed,
        }

        handler = handlers.get(method) or type_handlers.get(message_type)

        if handler:
            return handler(params)

        # Unknown message
        return {
            "protocol": "league.v2",
            "message_type": "ERROR",
            "sender": f"referee:{self.referee_id}",
            "timestamp": self._get_timestamp(),
            "error_code": "E099",
            "error_description": f"Unknown method: {method} or message_type: {message_type}"
        }

    def get_state(self) -> Dict[str, Any]:
        """Get current referee state."""
        return {
            "referee_id": self.referee_id,
            "display_name": self.display_name,
            "active_matches": len(self.active_matches),
            "registered": self.auth_token is not None
        }
