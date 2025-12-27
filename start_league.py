#!/usr/bin/env python3
"""
League Launcher - Starts all agents and initiates the league.

Usage:
    python3 start_league.py
"""

import subprocess
import time
import sys
import json
import urllib.request
import urllib.error
import signal
import os

# Configuration
LEAGUE_MANAGER_PORT = 8000
REFEREE_PORTS = [8001, 8002]
PLAYER_PORTS = [8101, 8102, 8103, 8104]

# Store processes for cleanup
processes = []


def cleanup(signum=None, frame=None):
    """Clean up all spawned processes."""
    print("\n\nShutting down all agents...")
    for p in processes:
        try:
            p.terminate()
            p.wait(timeout=2)
        except:
            try:
                p.kill()
            except:
                pass
    print("All agents stopped.")
    sys.exit(0)


signal.signal(signal.SIGINT, cleanup)
signal.signal(signal.SIGTERM, cleanup)


def wait_for_server(port: int, timeout: int = 10) -> bool:
    """Wait for a server to become available."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            req = urllib.request.Request(f"http://localhost:{port}/health")
            with urllib.request.urlopen(req, timeout=1):
                return True
        except:
            time.sleep(0.3)
    return False


def start_process(args: list, name: str) -> subprocess.Popen:
    """Start a subprocess and add it to the cleanup list."""
    print(f"  Starting {name}...")
    p = subprocess.Popen(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        cwd=os.path.dirname(os.path.abspath(__file__))
    )
    processes.append(p)
    return p


def send_start_league() -> dict:
    """Send START_LEAGUE message to league manager."""
    from datetime import datetime

    request_data = {
        "jsonrpc": "2.0",
        "method": "start_league",
        "params": {
            "protocol": "league.v2",
            "message_type": "START_LEAGUE",
            "sender": "launcher",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "conversation_id": "conv-start-league",
            "league_id": "league_2025_even_odd"
        },
        "id": 1
    }

    req = urllib.request.Request(
        f"http://localhost:{LEAGUE_MANAGER_PORT}/mcp",
        data=json.dumps(request_data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def get_status(port: int) -> dict:
    """Get status from an agent."""
    try:
        req = urllib.request.Request(f"http://localhost:{port}/status")
        with urllib.request.urlopen(req, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except:
        return {"error": "unavailable"}


def main():
    print("=" * 60)
    print("    Even/Odd League - Starting System")
    print("=" * 60)

    # Step 1: Start League Manager
    print("\n[1/4] Starting League Manager...")
    start_process(
        [sys.executable, "agents/league_manager/main.py", "--port", str(LEAGUE_MANAGER_PORT)],
        "League Manager"
    )

    if not wait_for_server(LEAGUE_MANAGER_PORT):
        print("ERROR: League Manager failed to start!")
        cleanup()

    print(f"  League Manager ready on port {LEAGUE_MANAGER_PORT}")

    # Step 2: Start Referees
    print("\n[2/4] Starting Referees...")
    for i, port in enumerate(REFEREE_PORTS, 1):
        ref_id = f"REF{i:02d}"
        start_process(
            [sys.executable, "agents/referee/main.py",
             "--referee-id", ref_id,
             "--display-name", f"Referee {['Alpha', 'Beta'][i-1]}",
             "--port", str(port)],
            f"Referee {ref_id}"
        )
        time.sleep(0.5)

    time.sleep(1)
    print(f"  Referees ready on ports {REFEREE_PORTS}")

    # Step 3: Start Players
    print("\n[3/4] Starting Players...")
    names = ["Alpha", "Beta", "Gamma", "Delta"]
    for i, port in enumerate(PLAYER_PORTS, 1):
        player_id = f"P{i:02d}"
        start_process(
            [sys.executable, "agents/player/main.py",
             "--player-id", player_id,
             "--display-name", f"Agent {names[i-1]}",
             "--port", str(port)],
            f"Player {player_id}"
        )
        time.sleep(0.3)

    time.sleep(2)
    print(f"  Players ready on ports {PLAYER_PORTS}")

    # Step 4: Start the league
    print("\n[4/4] Starting the league...")
    time.sleep(1)

    try:
        response = send_start_league()
        print("\nLeague start response:")
        print(json.dumps(response, indent=2))
    except Exception as e:
        print(f"ERROR starting league: {e}")
        cleanup()

    print("\n" + "=" * 60)
    print("  League is running! Press Ctrl+C to stop")
    print("=" * 60)
    print("\nStatus endpoints:")
    print(f"  League Manager: http://localhost:{LEAGUE_MANAGER_PORT}/status")
    for i, port in enumerate(REFEREE_PORTS, 1):
        print(f"  Referee {i}:      http://localhost:{port}/status")
    for i, port in enumerate(PLAYER_PORTS, 1):
        print(f"  Player {i}:       http://localhost:{port}/status")

    # Monitor the league
    print("\n" + "-" * 60)
    print("Monitoring league progress (Ctrl+C to stop)...")
    print("-" * 60)

    last_status = None
    while True:
        time.sleep(3)
        try:
            status = get_status(LEAGUE_MANAGER_PORT)
            if status != last_status:
                if "standings" in status and status["standings"]:
                    print(f"\n[Round {status.get('current_round', '?')}/{status.get('total_rounds', '?')}] "
                          f"Matches: {status.get('matches_completed', 0)} | Status: {status.get('status', '?')}")
                    print("Current standings:")
                    for s in status["standings"][:4]:
                        print(f"  {s['rank']}. {s['display_name']}: {s['points']} pts "
                              f"(W:{s['wins']} D:{s['draws']} L:{s['losses']})")
                last_status = status

                if status.get("status") == "completed":
                    print("\n" + "=" * 60)
                    print("LEAGUE COMPLETED!")
                    print("=" * 60)
                    print("\nFinal standings:")
                    for s in status["standings"]:
                        marker = " ** CHAMPION **" if s['rank'] == 1 else ""
                        print(f"  {s['rank']}. {s['display_name']}: {s['points']} pts{marker}")
                    print("\nPress Ctrl+C to exit...")

        except Exception as e:
            pass

        # Check if any process died
        for p in processes:
            if p.poll() is not None:
                # Process died, check output
                try:
                    out, _ = p.communicate(timeout=1)
                    if out:
                        print(f"\nProcess output:\n{out.decode()[:500]}")
                except:
                    pass


if __name__ == "__main__":
    main()
