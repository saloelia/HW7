#!/bin/bash
# Test all player agents
# Usage: ./test_all.sh [player_url]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLAYER_DIR="$SCRIPT_DIR/agents/player"

echo "========================================"
echo "Even/Odd League - Test Suite"
echo "========================================"
echo ""

# Check if a specific URL was provided
if [ -n "$1" ]; then
    echo "Testing single player at: $1"
    echo ""
    cd "$PLAYER_DIR"
    python3 test_player.py "$1"
    exit $?
fi

# Default: test all players on standard ports
BASE_PORT=8101
NUM_PLAYERS=4
TOTAL_PASSED=0
TOTAL_FAILED=0
PLAYERS_TESTED=0

echo "Testing players on ports $BASE_PORT-$((BASE_PORT + NUM_PLAYERS - 1))..."
echo ""

for i in $(seq 1 $NUM_PLAYERS); do
    PORT=$((BASE_PORT + i - 1))
    URL="http://localhost:$PORT/mcp"

    echo "========================================"
    echo "Testing P0$i at $URL"
    echo "========================================"

    # Check if player is running
    if ! curl -s "http://localhost:$PORT/health" > /dev/null 2>&1; then
        echo "[SKIP] P0$i not running on port $PORT"
        echo ""
        continue
    fi

    cd "$PLAYER_DIR"
    if python3 test_player.py "$URL"; then
        ((TOTAL_PASSED += 10))  # Assuming 10 tests per player
    else
        ((TOTAL_FAILED += 1))
    fi

    ((PLAYERS_TESTED += 1))
    echo ""
done

echo "========================================"
echo "Final Summary"
echo "========================================"
echo "Players tested: $PLAYERS_TESTED"
if [ $TOTAL_FAILED -eq 0 ] && [ $PLAYERS_TESTED -gt 0 ]; then
    echo "Status: ALL TESTS PASSED"
    exit 0
elif [ $PLAYERS_TESTED -eq 0 ]; then
    echo "Status: NO PLAYERS RUNNING"
    echo ""
    echo "Start players first with: ./run_players.sh"
    exit 1
else
    echo "Status: SOME TESTS FAILED"
    exit 1
fi
