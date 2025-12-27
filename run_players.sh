#!/bin/bash
# Run multiple player agents for testing
# Usage: ./run_players.sh [num_players]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLAYER_DIR="$SCRIPT_DIR/agents/player"

NUM_PLAYERS=${1:-4}
BASE_PORT=8101

echo "========================================"
echo "Even/Odd League - Player Launcher"
echo "========================================"
echo ""

# Check if players are already running
for i in $(seq 1 $NUM_PLAYERS); do
    PORT=$((BASE_PORT + i - 1))
    if lsof -i :$PORT > /dev/null 2>&1; then
        echo "Warning: Port $PORT is already in use. Skipping P0$i."
        continue
    fi
done

echo "Starting $NUM_PLAYERS player agents..."
echo ""

# Array to store PIDs
PIDS=()

# Start players
for i in $(seq 1 $NUM_PLAYERS); do
    PLAYER_ID="P0$i"
    PORT=$((BASE_PORT + i - 1))
    DISPLAY_NAME="Agent $PLAYER_ID"

    echo "Starting $PLAYER_ID on port $PORT..."

    cd "$PLAYER_DIR"
    python3 main.py \
        --player-id "$PLAYER_ID" \
        --display-name "$DISPLAY_NAME" \
        --port $PORT \
        --no-register \
        > /dev/null 2>&1 &

    PIDS+=($!)

    # Small delay between starts
    sleep 0.5
done

echo ""
echo "========================================"
echo "All players started!"
echo "========================================"
echo ""
echo "Player endpoints:"
for i in $(seq 1 $NUM_PLAYERS); do
    PORT=$((BASE_PORT + i - 1))
    echo "  P0$i: http://localhost:$PORT/mcp"
done
echo ""
echo "Health checks:"
for i in $(seq 1 $NUM_PLAYERS); do
    PORT=$((BASE_PORT + i - 1))
    echo "  curl http://localhost:$PORT/health"
done
echo ""
echo "PIDs: ${PIDS[*]}"
echo ""
echo "To stop all players: kill ${PIDS[*]}"
echo "Or press Ctrl+C"
echo ""

# Wait for any key or Ctrl+C
trap "echo ''; echo 'Stopping all players...'; kill ${PIDS[*]} 2>/dev/null; exit 0" INT TERM

# Keep script running and wait for children
wait
