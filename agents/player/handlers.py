"""
Message handlers for player agent.
Handles all incoming MCP messages according to league.v2 protocol.
"""

import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# Add SHARED to path for league_sdk
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

from strategy import get_strategy

# Try to import protocol constants from SDK
try:
    from league_sdk import ErrorCodes as SDKErrorCodes, GameResultStatus
    # Extend SDK error codes with internal errors
    class ErrorCodes(SDKErrorCodes):
        UNKNOWN_MESSAGE = "E099"  # Internal error for unknown messages
except ImportError:
    # Fallback if SDK not available
    class ErrorCodes:
        """Protocol error codes from CONTRACTS.md specification."""
        TIMEOUT_ERROR = "E001"
        MISSING_REQUIRED_FIELD = "E003"
        INVALID_PARITY_CHOICE = "E004"
        PLAYER_NOT_REGISTERED = "E005"
        CONNECTION_ERROR = "E009"
        AUTH_TOKEN_MISSING = "E011"
        AUTH_TOKEN_INVALID = "E012"
        INVALID_TIMESTAMP = "E021"
        UNKNOWN_MESSAGE = "E099"

    class GameResultStatus:
        WIN = "WIN"
        DRAW = "DRAW"
        TECHNICAL_LOSS = "TECHNICAL_LOSS"


# Response timeouts per CONTRACTS.md (in seconds)
class Timeouts:
    """Protocol timeouts from CONTRACTS.md specification."""
    GAME_JOIN_ACK = 5
    CHOOSE_PARITY_RESPONSE = 30
    REGISTRATION = 10
    DEFAULT = 10


class PlayerHandlers:
    """
    Handles all incoming messages for a player agent.
    """

    def __init__(self, player_id: str, display_name: str, auth_token: Optional[str] = None):
        """
        Initialize handlers.

        Args:
            player_id: This player's ID (e.g., 'P01')
            display_name: Display name for this player
            auth_token: Authentication token received during registration
        """
        self.player_id = player_id
        self.display_name = display_name
        self.auth_token = auth_token
        self.strategy = get_strategy()

        # Current match state
        self.current_match: Optional[Dict[str, Any]] = None
        self.match_history: list = []

    def set_auth_token(self, token: str) -> None:
        """Set the authentication token after registration."""
        self.auth_token = token

    def _get_timestamp(self) -> str:
        """Get current UTC timestamp in ISO-8601 format."""
        return datetime.utcnow().isoformat() + "Z"

    def handle_game_invitation(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle GAME_INVITATION message from referee.

        Expected params:
            - protocol: str
            - message_type: "GAME_INVITATION"
            - sender: str (referee ID)
            - timestamp: str
            - conversation_id: str
            - auth_token: str (referee's token)
            - league_id: str
            - round_id: int
            - match_id: str
            - game_type: str
            - role_in_match: str ("PLAYER_A" or "PLAYER_B")
            - opponent_id: str

        Returns:
            GAME_JOIN_ACK response
        """
        match_id = params.get("match_id", "")
        opponent_id = params.get("opponent_id", "")
        role = params.get("role_in_match", "")
        round_id = params.get("round_id", 0)
        conversation_id = params.get("conversation_id", "")

        # Store current match info
        self.current_match = {
            "match_id": match_id,
            "opponent_id": opponent_id,
            "role": role,
            "round_id": round_id,
            "league_id": params.get("league_id", ""),
            "game_type": params.get("game_type", "even_odd"),
        }

        # Return acceptance
        return {
            "protocol": "league.v2",
            "message_type": "GAME_JOIN_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "match_id": match_id,
            "player_id": self.player_id,
            "arrival_timestamp": self._get_timestamp(),
            "accept": True
        }

    def handle_choose_parity(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle CHOOSE_PARITY_CALL message from referee.

        Expected params (per CONTRACTS.md):
            - protocol: str
            - message_type: "CHOOSE_PARITY_CALL"
            - sender: str (referee ID, e.g., "referee:REF01")
            - timestamp: str (ISO-8601)
            - conversation_id: str
            - match_id: str
            - player_id: str
            - game_type: str (e.g., "even_odd")
            - context: object containing:
                - opponent_id: str
                - round_id: int
                - your_standings: object with wins, losses, draws
            - deadline: str (ISO-8601, 30 seconds from timestamp)

        Returns:
            CHOOSE_PARITY_RESPONSE with 'even' or 'odd'
        """
        match_id = params.get("match_id", "")
        conversation_id = params.get("conversation_id", "")
        context = params.get("context", {})
        opponent_id = context.get("opponent_id", "")

        # Use our opponent_id from current match if context doesn't have it
        if not opponent_id and self.current_match:
            opponent_id = self.current_match.get("opponent_id", "")

        # Make a strategic choice
        choice = self.strategy.choose(opponent_id, context)

        # Store choice for this match
        if self.current_match:
            self.current_match["my_choice"] = choice

        return {
            "protocol": "league.v2",
            "message_type": "CHOOSE_PARITY_RESPONSE",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "match_id": match_id,
            "player_id": self.player_id,
            "parity_choice": choice
        }

    def handle_game_over(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle GAME_OVER notification from referee.

        Expected params (per CONTRACTS.md):
            - protocol: str
            - message_type: "GAME_OVER"
            - sender: str (referee ID, e.g., "referee:REF01")
            - timestamp: str (ISO-8601)
            - conversation_id: str
            - match_id: str
            - game_type: str
            - game_result: dict containing:
                - status: str ("WIN", "DRAW", "TECHNICAL_LOSS")
                - winner_player_id: str or null
                - drawn_number: int
                - number_parity: str ("even" or "odd")
                - choices: dict {player_id: choice}
                - reason: str

        Returns:
            Acknowledgment response
        """
        match_id = params.get("match_id", "")
        conversation_id = params.get("conversation_id", "")
        game_result = params.get("game_result", {})

        winner_id = game_result.get("winner_player_id")
        status = game_result.get("status", "")
        choices = game_result.get("choices", {})
        drawn_number = game_result.get("drawn_number", 0)
        number_parity = game_result.get("number_parity", "")

        # Determine result from our perspective
        # Handle TECHNICAL_LOSS from CONTRACTS.md spec
        if status == GameResultStatus.TECHNICAL_LOSS:
            # Technical loss - determine if we lost or opponent did
            if winner_id and winner_id != self.player_id:
                result = GameResultStatus.TECHNICAL_LOSS
            elif winner_id == self.player_id:
                result = GameResultStatus.WIN  # We won by opponent's technical loss
            else:
                result = GameResultStatus.TECHNICAL_LOSS
        elif winner_id == self.player_id:
            result = GameResultStatus.WIN
        elif winner_id is None or status == GameResultStatus.DRAW:
            result = GameResultStatus.DRAW
        else:
            result = "LOSS"  # Regular loss (not a protocol status value)

        # Get opponent's choice
        opponent_id = ""
        opponent_choice = ""
        my_choice = choices.get(self.player_id, "")

        for pid, choice in choices.items():
            if pid != self.player_id:
                opponent_id = pid
                opponent_choice = choice
                break

        # Update strategy with match result
        if opponent_id and opponent_choice:
            self.strategy.update_from_match_result(
                opponent_id, my_choice, opponent_choice, result
            )

        # Store in match history
        match_record = {
            "match_id": match_id,
            "opponent_id": opponent_id,
            "result": result,
            "my_choice": my_choice,
            "opponent_choice": opponent_choice,
            "drawn_number": drawn_number,
            "number_parity": number_parity,
            "timestamp": self._get_timestamp()
        }
        self.match_history.append(match_record)

        # Clear current match
        self.current_match = None

        return {
            "protocol": "league.v2",
            "message_type": "GAME_OVER_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "match_id": match_id,
            "player_id": self.player_id,
            "acknowledged": True
        }

    def handle_round_announcement(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle ROUND_ANNOUNCEMENT from league manager.
        This is an informational message about upcoming round.

        Returns:
            Acknowledgment response
        """
        conversation_id = params.get("conversation_id", "")
        round_id = params.get("round_id", 0)

        return {
            "protocol": "league.v2",
            "message_type": "ROUND_ANNOUNCEMENT_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "player_id": self.player_id,
            "round_id": round_id,
            "acknowledged": True
        }

    def handle_standings_update(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle LEAGUE_STANDINGS_UPDATE from league manager.
        This is an informational message with current standings.

        Returns:
            Acknowledgment response
        """
        conversation_id = params.get("conversation_id", "")
        round_id = params.get("round_id", 0)

        return {
            "protocol": "league.v2",
            "message_type": "STANDINGS_UPDATE_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "player_id": self.player_id,
            "round_id": round_id,
            "acknowledged": True
        }

    def handle_round_completed(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle ROUND_COMPLETED notification from league manager.
        Sent when all matches in a round have completed.

        Expected params:
            - protocol: str
            - message_type: "ROUND_COMPLETED"
            - sender: str
            - timestamp: str
            - conversation_id: str
            - league_id: str
            - round_id: int
            - round_results: list of match results
            - updated_standings: list of standings

        Returns:
            ROUND_COMPLETED_ACK response
        """
        conversation_id = params.get("conversation_id", "")
        round_id = params.get("round_id", 0)

        return {
            "protocol": "league.v2",
            "message_type": "ROUND_COMPLETED_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "player_id": self.player_id,
            "round_id": round_id,
            "acknowledged": True
        }

    def handle_league_completed(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle LEAGUE_COMPLETED notification from league manager.
        Sent when all rounds in the league have finished.

        Expected params:
            - protocol: str
            - message_type: "LEAGUE_COMPLETED"
            - sender: str
            - timestamp: str
            - conversation_id: str
            - league_id: str
            - final_standings: list of final standings
            - total_rounds_played: int
            - league_winner: str (player_id)

        Returns:
            LEAGUE_COMPLETED_ACK response
        """
        conversation_id = params.get("conversation_id", "")
        league_id = params.get("league_id", "")

        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_COMPLETED_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "player_id": self.player_id,
            "league_id": league_id,
            "acknowledged": True
        }

    def handle_game_error(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle GAME_ERROR notification from referee.
        Sent when an error occurs during a game.

        Expected params (per CONTRACTS.md):
            - protocol: str
            - message_type: "GAME_ERROR"
            - sender: str
            - timestamp: str
            - conversation_id: str
            - match_id: str
            - error_code: str (E001, E003, E004, etc.)
            - error_description: str
            - affected_player: str (required)
            - action_required: str (required)
            - retry_info: object (optional) - contains retry_count, max_retries, next_retry_at
            - consequence: str (optional)

        Returns:
            GAME_ERROR_ACK response
        """
        conversation_id = params.get("conversation_id", "")
        match_id = params.get("match_id", "")
        error_code = params.get("error_code", "")
        affected_player = params.get("affected_player", "")
        action_required = params.get("action_required", "")
        retry_info = params.get("retry_info", {})
        consequence = params.get("consequence", "")

        # Determine if error affects us and if it's recoverable
        affects_us = affected_player == self.player_id

        # Check if retries are exhausted (no longer recoverable)
        is_recoverable = True
        if retry_info:
            retry_count = retry_info.get("retry_count", 0)
            max_retries = retry_info.get("max_retries", 3)
            if retry_count >= max_retries:
                is_recoverable = False

        # Clear current match if error is not recoverable and affects us
        if affects_us and not is_recoverable:
            self.current_match = None

        return {
            "protocol": "league.v2",
            "message_type": "GAME_ERROR_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "match_id": match_id,
            "player_id": self.player_id,
            "error_code": error_code,
            "acknowledged": True
        }

    def handle_league_error(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle LEAGUE_ERROR notification from league manager.
        Sent when a league-level error occurs.

        Expected params (per CONTRACTS.md):
            - protocol: str
            - message_type: "LEAGUE_ERROR"
            - sender: str ("league_manager")
            - timestamp: str (ISO-8601)
            - conversation_id: str
            - error_code: str (E001-E021)
            - error_description: str
            - original_message_type: str (optional)
            - context: object (optional) - additional error context

        Returns:
            LEAGUE_ERROR_ACK response
        """
        conversation_id = params.get("conversation_id", "")
        error_code = params.get("error_code", "")
        original_message_type = params.get("original_message_type", "")
        context = params.get("context", {})

        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_ERROR_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "player_id": self.player_id,
            "error_code": error_code,
            "acknowledged": True
        }

    def create_league_query(self, query_type: str, query_params: Optional[Dict[str, Any]] = None,
                            league_id: str = "") -> Dict[str, Any]:
        """
        Create a LEAGUE_QUERY message to send to league manager.

        Per CONTRACTS.md, supported query_types include:
            - GET_NEXT_MATCH
            - GET_STANDINGS
            - GET_PLAYER_STATS

        Args:
            query_type: Type of query (e.g., "GET_NEXT_MATCH")
            query_params: Optional parameters for the query
            league_id: League ID to query

        Returns:
            LEAGUE_QUERY message dict
        """
        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_QUERY",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": f"conv-query-{uuid.uuid4().hex[:8]}",
            "auth_token": self.auth_token or "",
            "league_id": league_id,
            "query_type": query_type,
            "query_params": query_params or {}
        }

    def handle_league_query_response(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle LEAGUE_QUERY_RESPONSE from league manager.

        Per CONTRACTS.md:
            - protocol: str
            - message_type: "LEAGUE_QUERY_RESPONSE"
            - sender: str
            - timestamp: str (ISO-8601)
            - conversation_id: str
            - query_type: str
            - success: bool
            - data: object (optional)

        Returns:
            Acknowledgment response
        """
        conversation_id = params.get("conversation_id", "")
        query_type = params.get("query_type", "")
        success = params.get("success", False)
        data = params.get("data", {})

        # Store relevant data for strategy use
        if success and query_type == "GET_NEXT_MATCH" and data:
            next_match = data.get("next_match", {})
            if next_match:
                # Prepare for upcoming match
                pass

        return {
            "protocol": "league.v2",
            "message_type": "LEAGUE_QUERY_RESPONSE_ACK",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "conversation_id": conversation_id,
            "auth_token": self.auth_token or "",
            "player_id": self.player_id,
            "query_type": query_type,
            "acknowledged": True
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
            "handle_game_invitation": self.handle_game_invitation,
            "choose_parity": self.handle_choose_parity,
            "notify_match_result": self.handle_game_over,
            "notify_round": self.handle_round_announcement,
            "update_standings": self.handle_standings_update,
            "notify_round_completed": self.handle_round_completed,
            "notify_league_completed": self.handle_league_completed,
            "notify_game_error": self.handle_game_error,
            "notify_league_error": self.handle_league_error,
        }

        # Also handle by message_type (per CONTRACTS.md)
        type_handlers = {
            "GAME_INVITATION": self.handle_game_invitation,
            "CHOOSE_PARITY_CALL": self.handle_choose_parity,
            "GAME_OVER": self.handle_game_over,
            "ROUND_ANNOUNCEMENT": self.handle_round_announcement,
            "LEAGUE_STANDINGS_UPDATE": self.handle_standings_update,
            "ROUND_COMPLETED": self.handle_round_completed,
            "LEAGUE_COMPLETED": self.handle_league_completed,
            "GAME_ERROR": self.handle_game_error,
            "LEAGUE_ERROR": self.handle_league_error,
            "LEAGUE_QUERY_RESPONSE": self.handle_league_query_response,
        }

        handler = handlers.get(method) or type_handlers.get(message_type)

        if handler:
            return handler(params)

        # Unknown message type
        return {
            "protocol": "league.v2",
            "message_type": "ERROR",
            "sender": f"player:{self.player_id}",
            "timestamp": self._get_timestamp(),
            "error_code": ErrorCodes.UNKNOWN_MESSAGE,
            "error_description": f"Unknown method: {method} or message_type: {message_type}"
        }

    def get_player_state(self) -> Dict[str, Any]:
        """
        Get current player state for debugging/queries.
        """
        return {
            "player_id": self.player_id,
            "display_name": self.display_name,
            "current_match": self.current_match,
            "matches_played": len(self.match_history),
            "recent_results": [m["result"] for m in self.match_history[-5:]]
        }
