#!/usr/bin/env python3
"""
Referee Agent - MCP Server for Even/Odd League

This is the main entry point for the referee agent.
It implements an HTTP server that handles JSON-RPC 2.0 requests at /mcp endpoint.
"""

import argparse
import json
import sys
import uuid
import time
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import urllib.request
import urllib.error

# Add SHARED to path for league_sdk
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

try:
    from league_sdk import ConfigLoader, JsonLogger
except ImportError:
    ConfigLoader = None
    JsonLogger = None

from handlers import RefereeHandlers


class RefereeState:
    """Global state for the referee agent."""

    def __init__(self, referee_id: str, display_name: str, port: int,
                 league_manager_url: str):
        self.referee_id = referee_id
        self.display_name = display_name
        self.port = port
        self.league_manager_url = league_manager_url
        self.auth_token: Optional[str] = None
        self.registered = False

        self.handlers = RefereeHandlers(referee_id, display_name, league_manager_url)

        # Initialize logger if available
        if JsonLogger:
            self.logger = JsonLogger(f"referee:{referee_id}", "league_2025_even_odd")
        else:
            self.logger = None

    def set_auth_token(self, token: str) -> None:
        """Set auth token after registration."""
        self.auth_token = token
        self.handlers.set_auth_token(token)
        self.registered = True

    def log(self, event_type: str, level: str = "INFO", **details) -> None:
        """Log an event."""
        if self.logger:
            self.logger.log(event_type, level, **details)
        else:
            timestamp = datetime.utcnow().isoformat() + "Z"
            print(f"[{timestamp}] [{level}] {event_type}: {details}" if details else f"[{timestamp}] [{level}] {event_type}")


# Global state
referee_state: Optional[RefereeState] = None


class MCPRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for MCP endpoint."""

    def log_message(self, format: str, *args) -> None:
        """Override to use our logging."""
        if referee_state:
            referee_state.log("HTTP_REQUEST", level="DEBUG", message=format % args)

    def _send_json_response(self, response: Dict, status_code: int = 200) -> None:
        """Send a JSON response."""
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode("utf-8"))

    def _send_error(self, code: int, message: str, request_id: Any = None) -> None:
        """Send a JSON-RPC error response."""
        response = {
            "jsonrpc": "2.0",
            "error": {
                "code": code,
                "message": message
            },
            "id": request_id
        }
        self._send_json_response(response, 400 if code != -32600 else 200)

    def do_POST(self) -> None:
        """Handle POST requests."""
        global referee_state

        # Parse URL path
        parsed = urlparse(self.path)

        # Only accept /mcp endpoint
        if parsed.path != "/mcp":
            self._send_error(-32600, f"Invalid endpoint: {parsed.path}")
            return

        # Read request body
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._send_error(-32700, "Empty request body")
            return

        try:
            body = self.rfile.read(content_length)
            request = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError as e:
            self._send_error(-32700, f"Parse error: {e}")
            return

        # Validate JSON-RPC 2.0 format
        if request.get("jsonrpc") != "2.0":
            self._send_error(-32600, "Invalid JSON-RPC version")
            return

        method = request.get("method", "")
        params = request.get("params", {})
        request_id = request.get("id")

        if not method:
            self._send_error(-32600, "Missing method", request_id)
            return

        # Log incoming message
        message_type = params.get("message_type", "UNKNOWN")
        if referee_state:
            referee_state.log(
                "MESSAGE_RECEIVED",
                level="DEBUG",
                method=method,
                message_type=message_type,
                sender=params.get("sender", "unknown")
            )

        # Handle the message
        try:
            result = referee_state.handlers.handle_message(method, params)

            response = {
                "jsonrpc": "2.0",
                "result": result,
                "id": request_id
            }
            self._send_json_response(response)

        except Exception as e:
            if referee_state:
                referee_state.log("HANDLER_ERROR", level="ERROR", error=str(e))
            import traceback
            traceback.print_exc()
            self._send_error(-32603, f"Internal error: {e}", request_id)

    def do_GET(self) -> None:
        """Handle GET requests for health checks and status."""
        parsed = urlparse(self.path)

        if parsed.path == "/health":
            response = {
                "status": "healthy",
                "referee_id": referee_state.referee_id if referee_state else None
            }
            self._send_json_response(response)
        elif parsed.path == "/status":
            if referee_state:
                response = referee_state.handlers.get_state()
                response["registered"] = referee_state.registered
            else:
                response = {"error": "Referee not initialized"}
            self._send_json_response(response)
        else:
            self._send_error(-32600, f"Unknown endpoint: {parsed.path}")


def register_with_league_manager(state: RefereeState) -> bool:
    """
    Send registration request to league manager.

    Returns:
        True if registration successful, False otherwise
    """
    request_data = {
        "jsonrpc": "2.0",
        "method": "register_referee",
        "params": {
            "protocol": "league.v2",
            "message_type": "REFEREE_REGISTER_REQUEST",
            "sender": f"referee:{state.referee_id}",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": f"conv-{state.referee_id}-reg-{uuid.uuid4().hex[:8]}",
            "referee_meta": {
                "display_name": state.display_name,
                "version": "1.0.0",
                "game_types": ["even_odd"],
                "contact_endpoint": f"http://localhost:{state.port}/mcp",
                "max_concurrent_matches": 2
            }
        },
        "id": 1
    }

    state.log("REGISTRATION_ATTEMPT", league_manager_url=state.league_manager_url)

    try:
        req = urllib.request.Request(
            state.league_manager_url,
            data=json.dumps(request_data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))

            if "result" in result:
                res = result["result"]
                if res.get("status") == "ACCEPTED":
                    state.set_auth_token(res.get("auth_token", ""))
                    state.log(
                        "REGISTRATION_SUCCESS",
                        referee_id=res.get("referee_id")
                    )
                    return True
                else:
                    state.log(
                        "REGISTRATION_REJECTED",
                        level="WARNING",
                        reason=res.get("reason", "Unknown")
                    )
                    return False
            elif "error" in result:
                state.log(
                    "REGISTRATION_ERROR",
                    level="ERROR",
                    error=result["error"]
                )
                return False

    except urllib.error.URLError as e:
        state.log("REGISTRATION_FAILED", level="ERROR", error=str(e))
        return False
    except Exception as e:
        state.log("REGISTRATION_FAILED", level="ERROR", error=str(e))
        return False

    return False


def run_server(state: RefereeState) -> None:
    """Run the HTTP server."""
    server_address = ("", state.port)
    httpd = HTTPServer(server_address, MCPRequestHandler)

    state.log("SERVER_STARTED", port=state.port)
    print(f"Referee {state.referee_id} listening on port {state.port}")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        state.log("SERVER_SHUTDOWN")
        print(f"\nReferee {state.referee_id} shutting down...")
        httpd.shutdown()


def main():
    """Main entry point."""
    global referee_state

    parser = argparse.ArgumentParser(description="Referee Agent for Even/Odd League")
    parser.add_argument("--referee-id", required=True, help="Referee ID (e.g., REF01)")
    parser.add_argument("--display-name", help="Display name for this referee")
    parser.add_argument("--port", type=int, required=True, help="Port to listen on")
    parser.add_argument("--league-manager", default="http://localhost:8000/mcp",
                        help="League manager URL")
    parser.add_argument("--no-register", action="store_true",
                        help="Don't auto-register with league manager")

    args = parser.parse_args()

    # Set display name
    display_name = args.display_name or f"Referee {args.referee_id}"

    # Initialize state
    referee_state = RefereeState(
        referee_id=args.referee_id,
        display_name=display_name,
        port=args.port,
        league_manager_url=args.league_manager
    )

    referee_state.log("REFEREE_INITIALIZED", display_name=display_name)

    # Start server in background thread
    server_thread = threading.Thread(target=run_server, args=(referee_state,), daemon=True)
    server_thread.start()

    # Give server time to start
    time.sleep(0.5)

    # Register with league manager if not disabled
    if not args.no_register:
        # Retry registration a few times
        for attempt in range(3):
            if register_with_league_manager(referee_state):
                break
            time.sleep(2)
        else:
            print(f"Warning: Could not register with league manager at {args.league_manager}")
            print("Referee will still accept incoming connections.")

    # Keep main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\nReferee {args.referee_id} shutting down...")
        sys.exit(0)


if __name__ == "__main__":
    main()
