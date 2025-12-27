#!/bin/bash
# Start the Even/Odd League with all agents

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# PIDs for cleanup
PIDS=()

cleanup() {
    echo -e "\n${YELLOW}Shutting down all agents...${NC}"
    for pid in "${PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null || true
        fi
    done
    echo -e "${GREEN}All agents stopped.${NC}"
    exit 0
}

trap cleanup SIGINT SIGTERM

echo -e "${BLUE}============================================${NC}"
echo -e "${BLUE}    Even/Odd League - Starting System       ${NC}"
echo -e "${BLUE}============================================${NC}"

# Step 1: Start League Manager
echo -e "\n${GREEN}[1/4] Starting League Manager on port 8000...${NC}"
python3 agents/league_manager/main.py --port 8000 &
PIDS+=($!)
sleep 1

# Check if league manager is running
if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${RED}Failed to start League Manager!${NC}"
    cleanup
fi
echo -e "${GREEN}League Manager started successfully${NC}"

# Step 2: Start Referees
echo -e "\n${GREEN}[2/4] Starting Referees...${NC}"

python3 agents/referee/main.py --referee-id REF01 --display-name "Referee Alpha" --port 8001 &
PIDS+=($!)
sleep 0.5

python3 agents/referee/main.py --referee-id REF02 --display-name "Referee Beta" --port 8002 &
PIDS+=($!)
sleep 1

echo -e "${GREEN}Referees started (REF01:8001, REF02:8002)${NC}"

# Step 3: Start Players
echo -e "\n${GREEN}[3/4] Starting Players...${NC}"

python3 agents/player/main.py --player-id P01 --display-name "Agent Alpha" --port 8101 &
PIDS+=($!)
sleep 0.3

python3 agents/player/main.py --player-id P02 --display-name "Agent Beta" --port 8102 &
PIDS+=($!)
sleep 0.3

python3 agents/player/main.py --player-id P03 --display-name "Agent Gamma" --port 8103 &
PIDS+=($!)
sleep 0.3

python3 agents/player/main.py --player-id P04 --display-name "Agent Delta" --port 8104 &
PIDS+=($!)
sleep 2

echo -e "${GREEN}Players started (P01:8101, P02:8102, P03:8103, P04:8104)${NC}"

# Step 4: Start the league
echo -e "\n${GREEN}[4/4] Starting the league...${NC}"
sleep 1

# Send START_LEAGUE message
START_RESPONSE=$(curl -s -X POST http://localhost:8000/mcp \
    -H "Content-Type: application/json" \
    -d '{
        "jsonrpc": "2.0",
        "method": "start_league",
        "params": {
            "protocol": "league.v2",
            "message_type": "START_LEAGUE",
            "sender": "launcher",
            "timestamp": "'$(date -u +"%Y-%m-%dT%H:%M:%SZ")'",
            "conversation_id": "conv-start-league",
            "league_id": "league_2025_even_odd"
        },
        "id": 1
    }')

echo -e "${BLUE}League start response:${NC}"
echo "$START_RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$START_RESPONSE"

echo -e "\n${BLUE}============================================${NC}"
echo -e "${BLUE}  League is running! Press Ctrl+C to stop   ${NC}"
echo -e "${BLUE}============================================${NC}"
echo -e "\n${YELLOW}Status endpoints:${NC}"
echo -e "  League Manager: http://localhost:8000/status"
echo -e "  Referee 1:      http://localhost:8001/status"
echo -e "  Referee 2:      http://localhost:8002/status"
echo -e "  Player 1:       http://localhost:8101/status"
echo -e "  Player 2:       http://localhost:8102/status"
echo -e "  Player 3:       http://localhost:8103/status"
echo -e "  Player 4:       http://localhost:8104/status"

# Wait for all processes
wait
