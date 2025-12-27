# Player Agent - Even/Odd League

A Python-based MCP player agent for the Even/Odd League protocol (league.v2).

## Overview

This player agent implements an HTTP server that responds to JSON-RPC 2.0 requests at the `/mcp` endpoint. It handles all required message types from the league protocol:

- **GAME_INVITATION** - Accepts game invitations and returns GAME_JOIN_ACK
- **CHOOSE_PARITY_CALL** - Chooses "even" or "odd" using a smart strategy
- **GAME_OVER** - Receives match results and updates internal state
- **ROUND_ANNOUNCEMENT** - Acknowledges round announcements
- **LEAGUE_STANDINGS_UPDATE** - Acknowledges standings updates

## Project Structure

```
agents/player/
├── main.py          # Entry point - HTTP server and registration
├── handlers.py      # Message handlers for all MCP messages
├── strategy.py      # Smart strategy for even/odd choices
├── requirements.txt # Python dependencies
└── README.md        # This file
```

## Requirements

- Python 3.10 or higher
- No external dependencies (uses Python standard library only)

## Running the Player Agent

### Basic Usage

```bash
cd agents/player
python main.py --player-id P01 --port 8101
```

### Full Options

```bash
python main.py \
    --player-id P01 \
    --display-name "My Smart Agent" \
    --port 8101 \
    --league-id league_2025_even_odd \
    --league-manager http://localhost:8000/mcp
```

### Command Line Arguments

| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `--player-id` | Yes | - | Player ID (e.g., P01, P02) |
| `--port` | Yes | - | Port to listen on (8101-8199) |
| `--display-name` | No | "Agent {player_id}" | Display name for the player |
| `--league-id` | No | league_2025_even_odd | League ID to join |
| `--league-manager` | No | http://localhost:8000/mcp | League manager URL |
| `--no-register` | No | False | Skip auto-registration with league manager |

## Running Multiple Players Locally

To test with 4 players, open 4 terminals and run:

```bash
# Terminal 1
python main.py --player-id P01 --port 8101

# Terminal 2
python main.py --player-id P02 --port 8102

# Terminal 3
python main.py --player-id P03 --port 8103

# Terminal 4
python main.py --player-id P04 --port 8104
```

## Strategy

The player uses a smart strategy that:

1. **Tracks opponent history** - Records all choices made by each opponent
2. **Detects patterns**:
   - Alternating patterns (even, odd, even, odd...)
   - Streak patterns (same choice multiple times)
   - Bias patterns (opponent favors one choice)
3. **Adapts choices** based on detected patterns
4. **Falls back to weighted random** when no pattern is detected

## API Endpoints

### POST /mcp
Main MCP endpoint for JSON-RPC 2.0 requests.

### GET /health
Health check endpoint. Returns:
```json
{"status": "healthy", "player_id": "P01"}
```

### GET /status
Status endpoint for debugging. Returns player state including current match and recent results.

## Protocol Compliance

This agent follows the league.v2 protocol specification:

- All responses include required fields: `protocol`, `message_type`, `sender`, `timestamp`, `conversation_id`
- Response times:
  - GAME_JOIN_ACK: within 5 seconds
  - CHOOSE_PARITY_RESPONSE: within 30 seconds
  - All other responses: within 10 seconds

## Testing

To test the player agent manually:

```bash
# Test health check
curl http://localhost:8101/health

# Test status
curl http://localhost:8101/status

# Test game invitation (example)
curl -X POST http://localhost:8101/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "handle_game_invitation",
    "params": {
      "protocol": "league.v2",
      "message_type": "GAME_INVITATION",
      "sender": "referee:REF01",
      "timestamp": "2025-01-15T10:15:00Z",
      "conversation_id": "conv-test-001",
      "auth_token": "tok-ref01-abc123",
      "league_id": "league_2025_even_odd",
      "round_id": 1,
      "match_id": "R1M1",
      "game_type": "even_odd",
      "role_in_match": "PLAYER_A",
      "opponent_id": "P02"
    },
    "id": 1
  }'
```

## Logs

When running with the league_sdk, logs are written to:
```
SHARED/logs/agents/player_P01.log.jsonl
```

## Author

Student Agent Implementation for HW7 - Even/Odd League Assignment
