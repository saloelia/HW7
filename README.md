# Even/Odd League - MCP Agent System

A multi-agent system implementing the Even/Odd League protocol (league.v2) using JSON-RPC 2.0 over HTTP.

## Project Overview

This project implements a complete Even/Odd League game system with three types of agents:
- **League Manager** - Orchestrates the tournament, manages registrations, and tracks standings
- **Referee** - Manages individual matches between players
- **Player** - Competes by choosing "even" or "odd"

The league follows a round-robin tournament format where players compete by choosing "even" or "odd", and a referee draws a random number (1-10) to determine the winner.

### Game Rules

1. Each player independently chooses "even" or "odd"
2. The referee draws a random number from 1 to 10
3. Players whose parity choice matches the drawn number's parity win
4. Scoring:
   - **WIN**: 3 points (player's choice matches number parity)
   - **DRAW**: 1 point each (both match or both don't match)
   - **LOSS**: 0 points (other player's choice matches)
   - **TECHNICAL_LOSS**: 0 points (timeout or error)

## Project Structure

```
HW7/
├── README.md                    # This file
├── CONTRACTS.md                 # Protocol specification
├── pyproject.toml              # Package configuration
├── requirements.txt            # Dependencies
├── .env.example                # Environment template
├── .gitignore                  # Git ignore rules
├── LICENSE                     # MIT License
├── start_league.py             # Main launcher script
├── start_league.sh             # Shell launcher script
├── run_players.sh              # Script to launch multiple players
├── agents/
│   ├── league_manager/
│   │   ├── main.py             # League Manager HTTP server
│   │   ├── handlers.py         # Message handlers
│   │   └── scheduler.py        # Round-robin scheduling
│   ├── referee/
│   │   ├── main.py             # Referee HTTP server
│   │   ├── handlers.py         # Message handlers & match flow
│   │   └── game_logic.py       # Even/Odd game rules
│   └── player/
│       ├── main.py             # Player agent HTTP server
│       ├── handlers.py         # Message handlers
│       ├── strategy.py         # Smart even/odd strategy
│       └── test_player.py      # Test suite
├── SHARED/
│   ├── league_sdk/             # Shared SDK library
│   └── config/                 # Configuration files
├── tests/                      # Unit tests (109 tests)
│   ├── test_game_logic.py      # Game logic tests
│   ├── test_strategy.py        # Strategy tests
│   ├── test_scheduler.py       # Scheduler tests
│   ├── test_config_models.py   # Config model tests
│   └── test_repositories.py    # Repository tests
├── analysis/                   # Research & Analysis
│   └── league_analysis.ipynb   # Jupyter analysis notebook
├── docs/                       # Documentation
│   ├── PROMPTS_BOOK.md         # AI development documentation
│   └── COST_ANALYSIS.md        # Cost analysis
└── HW7_Assignment_part2.pdf    # Assignment specification
```

## Requirements

- Python 3.10 or higher
- No external dependencies (uses Python standard library only)

## Quick Start - Run a Complete League

### Option 1: Using Python Launcher (Recommended)

```bash
cd /home/saloe/HW7
python3 start_league.py
```

This will:
1. Start the League Manager on port 8000
2. Start 2 Referees on ports 8001-8002
3. Start 4 Players on ports 8101-8104
4. Automatically start the league and run all matches
5. Display live standings as matches complete
6. Show final results when the league completes

Press `Ctrl+C` to stop all agents.

### Option 2: Using Shell Script

```bash
cd /home/saloe/HW7
./start_league.sh
```

### Option 3: Manual Step-by-Step

Open separate terminals for each component:

**Terminal 1 - League Manager:**
```bash
python3 agents/league_manager/main.py --port 8000
```

**Terminal 2 - Referee 1:**
```bash
python3 agents/referee/main.py --referee-id REF01 --port 8001
```

**Terminal 3 - Referee 2:**
```bash
python3 agents/referee/main.py --referee-id REF02 --port 8002
```

**Terminal 4-7 - Players:**
```bash
python3 agents/player/main.py --player-id P01 --port 8101
python3 agents/player/main.py --player-id P02 --port 8102
python3 agents/player/main.py --player-id P03 --port 8103
python3 agents/player/main.py --player-id P04 --port 8104
```

**Start the League:**
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "start_league",
    "params": {
      "protocol": "league.v2",
      "message_type": "START_LEAGUE",
      "sender": "launcher",
      "timestamp": "2025-01-15T10:00:00Z",
      "conversation_id": "conv-start-league",
      "league_id": "league_2025_even_odd"
    },
    "id": 1
  }'
```

## Agent Details

### League Manager

The central coordinator for the tournament.

**Command Line Arguments:**
| Argument | Default | Description |
|----------|---------|-------------|
| `--port` | 8000 | Port to listen on |
| `--league-id` | league_2025_even_odd | League identifier |

**Endpoints:**
- `POST /mcp` - Main MCP endpoint
- `GET /health` - Health check
- `GET /status` - League status and standings

**Example:**
```bash
python3 agents/league_manager/main.py --port 8000

# Check status
curl http://localhost:8000/status
```

### Referee

Manages individual matches between two players.

**Command Line Arguments:**
| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `--referee-id` | Yes | - | Referee ID (e.g., REF01) |
| `--port` | Yes | - | Port to listen on |
| `--display-name` | No | "Referee {id}" | Display name |
| `--league-manager` | No | http://localhost:8000/mcp | League manager URL |
| `--no-register` | No | False | Skip auto-registration |

**Example:**
```bash
python3 agents/referee/main.py --referee-id REF01 --port 8001 --display-name "Referee Alpha"
```

### Player

Competes in matches by choosing "even" or "odd".

**Command Line Arguments:**
| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `--player-id` | Yes | - | Player ID (e.g., P01) |
| `--port` | Yes | - | Port to listen on |
| `--display-name` | No | "Agent {id}" | Display name |
| `--league-manager` | No | http://localhost:8000/mcp | League manager URL |
| `--no-register` | No | False | Skip auto-registration |

**Example:**
```bash
python3 agents/player/main.py --player-id P01 --port 8101 --display-name "Smart Bot Alpha"
```

## Architecture

```
                    ┌─────────────────────┐
                    │   League Manager    │  Port 8000
                    │  - Registration     │
                    │  - Scheduling       │
                    │  - Standings        │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
              ▼                ▼                ▼
        ┌──────────┐    ┌──────────┐    ┌──────────┐
        │ Referee  │    │ Referee  │    │   ...    │
        │  REF01   │    │  REF02   │    │          │
        │ Port 8001│    │ Port 8002│    │          │
        └────┬─────┘    └────┬─────┘    └──────────┘
             │               │
        ┌────┴────┐     ┌────┴────┐
        ▼         ▼     ▼         ▼
    ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
    │ P01  │ │ P02  │ │ P03  │ │ P04  │
    │ 8101 │ │ 8102 │ │ 8103 │ │ 8104 │
    └──────┘ └──────┘ └──────┘ └──────┘
```

## Protocol Messages

### League Manager Messages
| Message | Direction | Description |
|---------|-----------|-------------|
| `REFEREE_REGISTER_REQUEST/RESPONSE` | Referee ↔ LM | Referee registration |
| `LEAGUE_REGISTER_REQUEST/RESPONSE` | Player ↔ LM | Player registration |
| `START_LEAGUE` / `LEAGUE_STATUS` | Launcher ↔ LM | Start the tournament |
| `ROUND_ANNOUNCEMENT` | LM → All | New round starting |
| `MATCH_RESULT_REPORT/ACK` | Referee ↔ LM | Report match result |
| `LEAGUE_STANDINGS_UPDATE` | LM → Players | Updated standings |
| `ROUND_COMPLETED` | LM → Players | Round finished |
| `LEAGUE_COMPLETED` | LM → All | Tournament finished |

### Referee Messages
| Message | Direction | Description |
|---------|-----------|-------------|
| `GAME_INVITATION` | Referee → Player | Invite to match |
| `GAME_JOIN_ACK` | Player → Referee | Accept invitation (5s timeout) |
| `CHOOSE_PARITY_CALL` | Referee → Player | Request parity choice |
| `CHOOSE_PARITY_RESPONSE` | Player → Referee | Parity choice (30s timeout) |
| `GAME_OVER` | Referee → Players | Match result |

## Testing

### Test Player Agent
```bash
cd /home/saloe/HW7/agents/player
python3 test_player.py http://localhost:8101/mcp
```

### Test All Players
```bash
cd /home/saloe/HW7
./test_all.sh
```

### Check Status Endpoints
```bash
# League Manager status
curl http://localhost:8000/status | python3 -m json.tool

# Referee status
curl http://localhost:8001/status

# Player status
curl http://localhost:8101/status
```

## Example Output

When you run `python3 start_league.py`, you'll see:

```
============================================================
    Even/Odd League - Starting System
============================================================

[1/4] Starting League Manager...
  League Manager ready on port 8000

[2/4] Starting Referees...
  Referees ready on ports [8001, 8002]

[3/4] Starting Players...
  Players ready on ports [8101, 8102, 8103, 8104]

[4/4] Starting the league...

League start response:
{
  "jsonrpc": "2.0",
  "result": {
    "message_type": "LEAGUE_STATUS",
    "status": "running",
    "current_round": 1,
    "total_rounds": 3
  }
}

============================================================
  League is running! Press Ctrl+C to stop
============================================================

[Round 1/3] Matches: 2 | Status: running
Current standings:
  1. Agent Alpha: 3 pts (W:1 D:0 L:0)
  2. Agent Beta: 3 pts (W:1 D:0 L:0)
  3. Agent Gamma: 0 pts (W:0 D:0 L:1)
  4. Agent Delta: 0 pts (W:0 D:0 L:1)

...

============================================================
LEAGUE COMPLETED!
============================================================

Final standings:
  1. Agent Alpha: 7 pts ** CHAMPION **
  2. Agent Beta: 5 pts
  3. Agent Gamma: 4 pts
  4. Agent Delta: 2 pts
```

## Troubleshooting

### Port already in use
```bash
# Find and kill process using the port
lsof -i :8000
kill -9 <PID>
```

### Agent won't register
- Ensure League Manager is running first
- Check that the league manager URL is correct
- Use `--no-register` flag to start without registration

### Connection refused
- Verify the agent is running: `curl http://localhost:<port>/health`
- Check firewall settings

### No matches starting
- Ensure at least 2 players and 1 referee are registered
- Check `http://localhost:8000/status` for registration counts
- Send START_LEAGUE message if not already started

## Error Codes

| Code | Name | Description |
|------|------|-------------|
| E001 | TIMEOUT_ERROR | Response timeout |
| E003 | MISSING_REQUIRED_FIELD | Required field missing |
| E004 | INVALID_PARITY_CHOICE | Invalid choice (not "even"/"odd") |
| E005 | PLAYER_NOT_REGISTERED | Player not registered |
| E009 | CONNECTION_ERROR | Connection failed |
| E011 | AUTH_TOKEN_MISSING | Missing auth token |
| E012 | AUTH_TOKEN_INVALID | Invalid auth token |

## Response Timeouts

| Message Type | Timeout | Consequence |
|--------------|---------|-------------|
| GAME_JOIN_ACK | 5 seconds | Player forfeits match |
| CHOOSE_PARITY_RESPONSE | 30 seconds | Technical loss |
| Registration | 10 seconds | Registration fails |

## Research & Analysis

This project includes comprehensive research and analysis components:

### Analysis Notebook

Located at `analysis/league_analysis.ipynb`, the Jupyter notebook contains:

- **Game Theory Analysis**: Mathematical analysis of expected values and fairness
- **Strategy Simulation**: Comparison of different strategies (Random, Biased, Smart)
- **Parameter Sensitivity**: Analysis of player count, timeout, and referee distribution
- **Statistical Analysis**: Win rate distributions and performance metrics
- **Performance Benchmarks**: Throughput and latency measurements

To run the analysis:
```bash
cd /home/saloe/HW7/analysis
jupyter notebook league_analysis.ipynb
```

Or run as Python script:
```bash
cd /home/saloe/HW7
python3 -c "import nbformat; from nbconvert.preprocessors import ExecutePreprocessor; nb = nbformat.read('analysis/league_analysis.ipynb', as_version=4); ep = ExecutePreprocessor(); ep.preprocess(nb)"
```

### Key Research Findings

| Analysis Area | Key Finding |
|--------------|-------------|
| Game Fairness | 50% probability for each parity - mathematically fair |
| Expected Points | 1.25 points per game with random strategy |
| Optimal Referees | 2 refs for 4 players, 4 refs for 8+ players |
| Smart Strategy | Can exploit biased opponents (>65% bias threshold) |
| Scalability | O(n²) matches, linear time with parallel refs |

### Documentation

- `docs/PROMPTS_BOOK.md` - AI-assisted development documentation
- `docs/COST_ANALYSIS.md` - Development and runtime cost analysis

## Author

Student Implementation for HW7 - Even/Odd League Assignment
