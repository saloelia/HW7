#!/usr/bin/env python3
"""
League Manager Agent - MCP Server for Even/Odd League

This is the main entry point for the league manager agent.
It implements an HTTP server that handles JSON-RPC 2.0 requests at /mcp endpoint.
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# Add SHARED to path for league_sdk
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

try:
    from league_sdk import ConfigLoader, JsonLogger
except ImportError:
    ConfigLoader = None
    JsonLogger = None

from handlers import LeagueManagerHandlers


class LeagueManagerState:
    """Global state for the league manager agent."""

    def __init__(self, league_id: str, port: int):
        self.league_id = league_id
        self.port = port
        self.handlers = LeagueManagerHandlers(league_id)

        # Initialize logger if available
        if JsonLogger:
            self.logger = JsonLogger("league_manager", league_id)
        else:
            self.logger = None

    def log(self, event_type: str, level: str = "INFO", **details) -> None:
        """Log an event."""
        if self.logger:
            self.logger.log(event_type, level, **details)
        else:
            timestamp = datetime.utcnow().isoformat() + "Z"
            print(f"[{timestamp}] [{level}] {event_type}: {details}" if details else f"[{timestamp}] [{level}] {event_type}")


# Global state
manager_state: Optional[LeagueManagerState] = None


class MCPRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for MCP endpoint."""

    def log_message(self, format: str, *args) -> None:
        """Override to use our logging."""
        if manager_state:
            manager_state.log("HTTP_REQUEST", level="DEBUG", message=format % args)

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
        global manager_state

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
        if manager_state:
            manager_state.log(
                "MESSAGE_RECEIVED",
                level="DEBUG",
                method=method,
                message_type=message_type,
                sender=params.get("sender", "unknown")
            )

        # Handle the message
        try:
            result = manager_state.handlers.handle_message(method, params)

            # Log outgoing response
            if manager_state:
                manager_state.log(
                    "MESSAGE_SENT",
                    level="DEBUG",
                    message_type=result.get("message_type", "UNKNOWN"),
                    recipient=params.get("sender", "unknown")
                )

            response = {
                "jsonrpc": "2.0",
                "result": result,
                "id": request_id
            }
            self._send_json_response(response)

        except Exception as e:
            if manager_state:
                manager_state.log("HANDLER_ERROR", level="ERROR", error=str(e))
            import traceback
            traceback.print_exc()
            self._send_error(-32603, f"Internal error: {e}", request_id)

    def do_GET(self) -> None:
        """Handle GET requests for health checks and status."""
        parsed = urlparse(self.path)

        if parsed.path == "/health":
            response = {
                "status": "healthy",
                "league_id": manager_state.league_id if manager_state else None
            }
            self._send_json_response(response)
        elif parsed.path == "/status":
            if manager_state:
                response = manager_state.handlers.get_state()
            else:
                response = {"error": "League manager not initialized"}
            self._send_json_response(response)
        else:
            self._send_error(-32600, f"Unknown endpoint: {parsed.path}")


def run_server(state: LeagueManagerState) -> None:
    """Run the HTTP server."""
    server_address = ("", state.port)
    httpd = HTTPServer(server_address, MCPRequestHandler)

    state.log("SERVER_STARTED", port=state.port)
    print(f"\n{'='*60}")
    print(f"League Manager started on port {state.port}")
    print(f"League ID: {state.league_id}")
    print(f"Endpoint: http://localhost:{state.port}/mcp")
    print(f"Status: http://localhost:{state.port}/status")
    print(f"{'='*60}\n")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        state.log("SERVER_SHUTDOWN")
        print(f"\nLeague Manager shutting down...")
        httpd.shutdown()


def main():
    """Main entry point."""
    global manager_state

    parser = argparse.ArgumentParser(description="League Manager for Even/Odd League")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    parser.add_argument("--league-id", default="league_2025_even_odd", help="League ID")

    args = parser.parse_args()

    # Initialize state
    manager_state = LeagueManagerState(
        league_id=args.league_id,
        port=args.port
    )

    manager_state.log("LEAGUE_MANAGER_INITIALIZED", league_id=args.league_id)

    # Run server
    run_server(manager_state)


if __name__ == "__main__":
    main()
