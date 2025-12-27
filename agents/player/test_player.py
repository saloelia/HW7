#!/usr/bin/env python3
"""
Test script for Player Agent.
Tests all message handlers and verifies protocol compliance.
"""

import json
import urllib.request
import urllib.error
import sys
from datetime import datetime
from typing import Dict, Any, Optional


class PlayerTester:
    """Test client for player agent."""

    def __init__(self, player_url: str = "http://localhost:8101/mcp"):
        self.player_url = player_url
        self.tests_passed = 0
        self.tests_failed = 0

    def send_request(self, method: str, params: Dict[str, Any], request_id: int = 1) -> Optional[Dict]:
        """Send a JSON-RPC request to the player agent."""
        request_data = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": request_id
        }

        try:
            req = urllib.request.Request(
                self.player_url,
                data=json.dumps(request_data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )

            with urllib.request.urlopen(req, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as e:
            print(f"  [ERROR] Connection failed: {e}")
            return None
        except Exception as e:
            print(f"  [ERROR] Request failed: {e}")
            return None

    def check_response(self, response: Optional[Dict], expected_type: str,
                       required_fields: list) -> bool:
        """Verify response structure and required fields."""
        if response is None:
            return False

        if "result" not in response:
            print(f"  [FAIL] No 'result' in response")
            return False

        result = response["result"]

        # Check message type
        if result.get("message_type") != expected_type:
            print(f"  [FAIL] Expected message_type '{expected_type}', got '{result.get('message_type')}'")
            return False

        # Check required fields
        for field in required_fields:
            if field not in result:
                print(f"  [FAIL] Missing required field: {field}")
                return False

        # Check protocol version
        if result.get("protocol") != "league.v2":
            print(f"  [WARN] Protocol version mismatch: {result.get('protocol')}")

        return True

    def test_game_invitation(self) -> bool:
        """Test GAME_INVITATION handler."""
        print("\n[TEST] GAME_INVITATION -> GAME_JOIN_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "GAME_INVITATION",
            "sender": "referee:REF01",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-test-001",
            "auth_token": "tok-ref01-abc123",
            "league_id": "league_2025_even_odd",
            "round_id": 1,
            "match_id": "R1M1",
            "game_type": "even_odd",
            "role_in_match": "PLAYER_A",
            "opponent_id": "P02"
        }

        response = self.send_request("handle_game_invitation", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "conversation_id", "match_id", "player_id", "accept"
        ]

        if self.check_response(response, "GAME_JOIN_ACK", required_fields):
            result = response["result"]
            if result.get("accept") == True:
                print("  [PASS] Game invitation accepted correctly")
                return True
            else:
                print("  [FAIL] Game invitation should be accepted")
                return False
        return False

    def test_choose_parity(self) -> bool:
        """Test CHOOSE_PARITY_CALL handler."""
        print("\n[TEST] CHOOSE_PARITY_CALL -> CHOOSE_PARITY_RESPONSE")

        params = {
            "protocol": "league.v2",
            "message_type": "CHOOSE_PARITY_CALL",
            "sender": "referee:REF01",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-test-001",
            "auth_token": "tok-ref01-abc123",
            "match_id": "R1M1",
            "player_id": "P01",
            "game_type": "even_odd",
            "context": {
                "opponent_id": "P02",
                "round_id": 1,
                "your_standings": {"wins": 0, "losses": 0, "draws": 0}
            },
            "deadline": datetime.utcnow().isoformat() + "Z"
        }

        response = self.send_request("choose_parity", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "conversation_id", "match_id", "player_id", "parity_choice"
        ]

        if self.check_response(response, "CHOOSE_PARITY_RESPONSE", required_fields):
            result = response["result"]
            choice = result.get("parity_choice")
            if choice in ["even", "odd"]:
                print(f"  [PASS] Valid parity choice: {choice}")
                return True
            else:
                print(f"  [FAIL] Invalid parity choice: {choice}")
                return False
        return False

    def test_game_over(self) -> bool:
        """Test GAME_OVER (notify_match_result) handler."""
        print("\n[TEST] GAME_OVER -> GAME_OVER_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "GAME_OVER",
            "sender": "referee:REF01",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-test-001",
            "auth_token": "tok-ref01-abc123",
            "match_id": "R1M1",
            "game_type": "even_odd",
            "game_result": {
                "status": "WIN",
                "winner_player_id": "P01",
                "drawn_number": 8,
                "number_parity": "even",
                "choices": {
                    "P01": "even",
                    "P02": "odd"
                },
                "reason": "P01 chose even, number was 8 (even)"
            }
        }

        response = self.send_request("notify_match_result", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "match_id", "player_id", "acknowledged"
        ]

        if self.check_response(response, "GAME_OVER_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] Game over acknowledged correctly")
                return True
            else:
                print("  [FAIL] Game over should be acknowledged")
                return False
        return False

    def test_round_announcement(self) -> bool:
        """Test ROUND_ANNOUNCEMENT handler."""
        print("\n[TEST] ROUND_ANNOUNCEMENT -> ROUND_ANNOUNCEMENT_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "ROUND_ANNOUNCEMENT",
            "sender": "league_manager",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-round-1",
            "league_id": "league_2025_even_odd",
            "round_id": 1,
            "matches": [
                {
                    "match_id": "R1M1",
                    "game_type": "even_odd",
                    "player_A_id": "P01",
                    "player_B_id": "P02",
                    "referee_endpoint": "http://localhost:8001/mcp"
                }
            ]
        }

        response = self.send_request("notify_round", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "player_id", "acknowledged"
        ]

        if self.check_response(response, "ROUND_ANNOUNCEMENT_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] Round announcement acknowledged correctly")
                return True
            else:
                print("  [FAIL] Round announcement should be acknowledged")
                return False
        return False

    def test_standings_update(self) -> bool:
        """Test LEAGUE_STANDINGS_UPDATE handler."""
        print("\n[TEST] LEAGUE_STANDINGS_UPDATE -> STANDINGS_UPDATE_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "LEAGUE_STANDINGS_UPDATE",
            "sender": "league_manager",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-standings-1",
            "league_id": "league_2025_even_odd",
            "round_id": 1,
            "standings": [
                {
                    "rank": 1,
                    "player_id": "P01",
                    "display_name": "Agent Alpha",
                    "played": 1,
                    "wins": 1,
                    "draws": 0,
                    "losses": 0,
                    "points": 3
                }
            ]
        }

        response = self.send_request("update_standings", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "player_id", "acknowledged"
        ]

        if self.check_response(response, "STANDINGS_UPDATE_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] Standings update acknowledged correctly")
                return True
            else:
                print("  [FAIL] Standings update should be acknowledged")
                return False
        return False

    def test_round_completed(self) -> bool:
        """Test ROUND_COMPLETED handler."""
        print("\n[TEST] ROUND_COMPLETED -> ROUND_COMPLETED_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "ROUND_COMPLETED",
            "sender": "league_manager",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-round-complete-1",
            "league_id": "league_2025_even_odd",
            "round_id": 1,
            "round_results": [
                {
                    "match_id": "R1M1",
                    "winner_player_id": "P01",
                    "player_A_id": "P01",
                    "player_B_id": "P02"
                }
            ],
            "updated_standings": [
                {
                    "rank": 1,
                    "player_id": "P01",
                    "points": 3
                }
            ]
        }

        response = self.send_request("notify_round_completed", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "player_id", "acknowledged"
        ]

        if self.check_response(response, "ROUND_COMPLETED_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] Round completed acknowledged correctly")
                return True
            else:
                print("  [FAIL] Round completed should be acknowledged")
                return False
        return False

    def test_league_completed(self) -> bool:
        """Test LEAGUE_COMPLETED handler."""
        print("\n[TEST] LEAGUE_COMPLETED -> LEAGUE_COMPLETED_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "LEAGUE_COMPLETED",
            "sender": "league_manager",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-league-complete-1",
            "league_id": "league_2025_even_odd",
            "final_standings": [
                {
                    "rank": 1,
                    "player_id": "P01",
                    "display_name": "Agent Alpha",
                    "points": 9
                }
            ],
            "total_rounds_played": 3,
            "league_winner": "P01"
        }

        response = self.send_request("notify_league_completed", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "player_id", "acknowledged"
        ]

        if self.check_response(response, "LEAGUE_COMPLETED_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] League completed acknowledged correctly")
                return True
            else:
                print("  [FAIL] League completed should be acknowledged")
                return False
        return False

    def test_game_error(self) -> bool:
        """Test GAME_ERROR handler."""
        print("\n[TEST] GAME_ERROR -> GAME_ERROR_ACK")

        # Updated to match CONTRACTS.md specification
        params = {
            "protocol": "league.v2",
            "message_type": "GAME_ERROR",
            "sender": "referee:REF01",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-error-1",
            "match_id": "R1M1",
            "error_code": "E001",
            "error_description": "TIMEOUT_ERROR",
            "affected_player": "P01",
            "action_required": "CHOOSE_PARITY_RESPONSE",
            "retry_info": {
                "retry_count": 1,
                "max_retries": 3,
                "next_retry_at": datetime.utcnow().isoformat() + "Z"
            },
            "consequence": "Technical loss if max retries exceeded"
        }

        response = self.send_request("notify_game_error", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "player_id", "acknowledged"
        ]

        if self.check_response(response, "GAME_ERROR_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] Game error acknowledged correctly")
                return True
            else:
                print("  [FAIL] Game error should be acknowledged")
                return False
        return False

    def test_league_error(self) -> bool:
        """Test LEAGUE_ERROR handler."""
        print("\n[TEST] LEAGUE_ERROR -> LEAGUE_ERROR_ACK")

        # Updated to match CONTRACTS.md specification
        params = {
            "protocol": "league.v2",
            "message_type": "LEAGUE_ERROR",
            "sender": "league_manager",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-league-error-1",
            "error_code": "E012",
            "error_description": "AUTH_TOKEN_INVALID",
            "original_message_type": "LEAGUE_QUERY",
            "context": {
                "provided_token": "tok-invalid-xxx",
                "expected_format": "tok-{agent_id}-{hash}"
            }
        }

        response = self.send_request("notify_league_error", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "player_id", "acknowledged"
        ]

        if self.check_response(response, "LEAGUE_ERROR_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] League error acknowledged correctly")
                return True
            else:
                print("  [FAIL] League error should be acknowledged")
                return False
        return False

    def test_health_endpoint(self) -> bool:
        """Test /health endpoint."""
        print("\n[TEST] GET /health")

        try:
            health_url = self.player_url.replace("/mcp", "/health")
            req = urllib.request.Request(health_url, method="GET")
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode("utf-8"))
                if data.get("status") == "healthy":
                    print(f"  [PASS] Health check OK - player_id: {data.get('player_id')}")
                    return True
                else:
                    print(f"  [FAIL] Unexpected health response: {data}")
                    return False
        except Exception as e:
            print(f"  [FAIL] Health check failed: {e}")
            return False

    def test_game_over_technical_loss(self) -> bool:
        """Test GAME_OVER with TECHNICAL_LOSS status (per CONTRACTS.md)."""
        print("\n[TEST] GAME_OVER (TECHNICAL_LOSS) -> GAME_OVER_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "GAME_OVER",
            "sender": "referee:REF01",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-test-002",
            "match_id": "R1M2",
            "game_type": "even_odd",
            "game_result": {
                "status": "TECHNICAL_LOSS",
                "winner_player_id": "P01",
                "drawn_number": 0,
                "number_parity": "",
                "choices": {},
                "reason": "P02 timed out - technical loss"
            }
        }

        response = self.send_request("notify_match_result", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "match_id", "player_id", "acknowledged"
        ]

        if self.check_response(response, "GAME_OVER_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] Technical loss game over acknowledged correctly")
                return True
            else:
                print("  [FAIL] Technical loss should be acknowledged")
                return False
        return False

    def test_league_query_response(self) -> bool:
        """Test LEAGUE_QUERY_RESPONSE handler (per CONTRACTS.md)."""
        print("\n[TEST] LEAGUE_QUERY_RESPONSE -> LEAGUE_QUERY_RESPONSE_ACK")

        params = {
            "protocol": "league.v2",
            "message_type": "LEAGUE_QUERY_RESPONSE",
            "sender": "league_manager",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-query-001",
            "query_type": "GET_NEXT_MATCH",
            "success": True,
            "data": {
                "next_match": {
                    "match_id": "R2M1",
                    "round_id": 2,
                    "opponent_id": "P03",
                    "referee_endpoint": "http://localhost:8001/mcp"
                }
            }
        }

        response = self.send_request("handle_league_query_response", params)

        required_fields = [
            "protocol", "message_type", "sender", "timestamp",
            "player_id", "acknowledged"
        ]

        if self.check_response(response, "LEAGUE_QUERY_RESPONSE_ACK", required_fields):
            result = response["result"]
            if result.get("acknowledged") == True:
                print("  [PASS] League query response acknowledged correctly")
                return True
            else:
                print("  [FAIL] League query response should be acknowledged")
                return False
        return False

    def run_all_tests(self) -> tuple:
        """Run all tests and return (passed, failed) counts."""
        print("=" * 60)
        print("Player Agent Test Suite")
        print("=" * 60)

        tests = [
            ("Health Endpoint", self.test_health_endpoint),
            ("Game Invitation", self.test_game_invitation),
            ("Choose Parity", self.test_choose_parity),
            ("Game Over", self.test_game_over),
            ("Game Over (Technical Loss)", self.test_game_over_technical_loss),
            ("Round Announcement", self.test_round_announcement),
            ("Standings Update", self.test_standings_update),
            ("Round Completed", self.test_round_completed),
            ("League Completed", self.test_league_completed),
            ("Game Error", self.test_game_error),
            ("League Error", self.test_league_error),
            ("League Query Response", self.test_league_query_response),
        ]

        passed = 0
        failed = 0

        for name, test_func in tests:
            try:
                if test_func():
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"  [ERROR] Test '{name}' raised exception: {e}")
                failed += 1

        print("\n" + "=" * 60)
        print(f"Results: {passed} passed, {failed} failed")
        print("=" * 60)

        return (passed, failed)


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        player_url = sys.argv[1]
    else:
        player_url = "http://localhost:8101/mcp"

    print(f"Testing player at: {player_url}")

    tester = PlayerTester(player_url)
    passed, failed = tester.run_all_tests()

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
