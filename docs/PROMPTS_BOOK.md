# Prompts Book - AI-Assisted Development Documentation

## Overview

This document records the AI-assisted development process for the Even/Odd League project, including significant prompts, best practices discovered, and lessons learned.

**Development Period:** December 2025
**AI Model Used:** Claude (Anthropic)
**Total Development Sessions:** Multiple iterative sessions

---

## Table of Contents

1. [Project Initialization](#1-project-initialization)
2. [Architecture Design](#2-architecture-design)
3. [Core Implementation](#3-core-implementation)
4. [Testing Strategy](#4-testing-strategy)
5. [Documentation](#5-documentation)
6. [Best Practices Learned](#6-best-practices-learned)
7. [Prompt Engineering Insights](#7-prompt-engineering-insights)

---

## 1. Project Initialization

### Prompt 1.1: Project Understanding

```
Read the assignment PDF and understand the requirements for implementing
an Even/Odd League system with League Manager, Referee, and Player agents
using JSON-RPC 2.0 over HTTP.
```

**Key Outcomes:**
- Identified three agent types (League Manager, Referee, Player)
- Understood JSON-RPC 2.0 protocol requirements
- Mapped out message flow between agents

### Prompt 1.2: Project Structure Setup

```
Create a well-organized project structure following Python best practices
with proper separation of concerns between agents and shared utilities.
```

**Generated Structure:**
```
HW7/
├── agents/
│   ├── league_manager/
│   ├── referee/
│   └── player/
├── SHARED/
│   └── league_sdk/
├── tests/
└── config/
```

---

## 2. Architecture Design

### Prompt 2.1: Agent Communication Design

```
Design the communication protocol between League Manager, Referee, and
Player agents. Each agent should:
1. Have its own HTTP server
2. Use JSON-RPC 2.0 for messages
3. Follow the protocol specification in CONTRACTS.md
```

**Design Decisions:**
- Each agent runs independent HTTP server
- Message types defined as constants
- Shared SDK for common functionality
- Token-based authentication for security

### Prompt 2.2: Round-Robin Scheduler

```
Implement a round-robin tournament scheduler that:
1. Ensures each player plays against every other player exactly once
2. Maximizes parallel matches using available referees
3. Prevents same player from playing twice in same round
```

**Algorithm Used:**
- Circle method for round-robin scheduling
- Referee load balancing via round-robin assignment
- Match ID generation: R{round}M{match}

---

## 3. Core Implementation

### Prompt 3.1: Game Logic Implementation

```
Implement the Even/Odd game logic:
- Players choose "even" or "odd"
- Referee draws random number 1-10
- Player matching the parity wins
- Handle draws (both match or neither match)
```

**Key Implementation Details:**
```python
class EvenOddGame:
    def evaluate(self):
        number = random.randint(1, 10)
        parity = 'even' if number % 2 == 0 else 'odd'
        # Determine winner based on parity match
```

### Prompt 3.2: Smart Strategy Design

```
Create a player strategy that:
1. Tracks opponent history
2. Detects patterns (alternating, bias, streaks)
3. Adapts choices based on opponent behavior
4. Falls back to weighted random when no pattern detected
```

**Strategy Features:**
- Opponent history tracking per player
- Bias detection (>65% threshold)
- Alternating pattern detection
- Streak analysis
- Adaptive weighted random

### Prompt 3.3: Error Handling

```
Implement comprehensive error handling with:
- Defined error codes (E001-E012)
- Timeout handling for all operations
- Graceful degradation on failures
- Clear error messages for debugging
```

**Error Code System:**
| Code | Description |
|------|-------------|
| E001 | Timeout error |
| E003 | Missing required field |
| E004 | Invalid parity choice |
| E005 | Player not registered |
| E009 | Connection error |
| E011 | Auth token missing |
| E012 | Auth token invalid |

---

## 4. Testing Strategy

### Prompt 4.1: Unit Test Design

```
Create comprehensive unit tests for:
1. Game logic (EvenOddGame class)
2. Strategy (SmartStrategy class)
3. Scheduler (round-robin generation)
4. Configuration models
5. Data repositories

Include edge cases and error conditions.
```

**Test Coverage:**
- `test_game_logic.py` - 24 tests
- `test_strategy.py` - 23 tests
- `test_scheduler.py` - 15 tests
- `test_config_models.py` - 22 tests
- `test_repositories.py` - 25 tests
- **Total: 109 tests**

### Prompt 4.2: Integration Testing

```
Create a launcher script that:
1. Starts all agents in correct order
2. Waits for registration completion
3. Initiates league start
4. Monitors progress and displays standings
5. Handles graceful shutdown on Ctrl+C
```

---

## 5. Documentation

### Prompt 5.1: README Creation

```
Create a comprehensive README.md including:
- Project overview and game rules
- Installation instructions
- Multiple ways to run the system
- Architecture diagram (ASCII)
- Protocol message documentation
- Troubleshooting guide
- Error code reference
```

### Prompt 5.2: Code Documentation

```
Add docstrings to all public functions and classes following
Google style docstrings with:
- Brief description
- Args documentation
- Returns documentation
- Example usage where helpful
```

---

## 6. Best Practices Learned

### 6.1 Project Organization

- **Separation of Concerns**: Keep handlers, logic, and data separate
- **Shared SDK**: Common code in reusable library
- **Configuration Files**: External JSON for all settings
- **Type Hints**: Use throughout for better IDE support

### 6.2 AI-Assisted Development

1. **Iterative Refinement**: Start simple, add complexity
2. **Clear Requirements**: Specific prompts yield better results
3. **Code Review**: Always review AI-generated code
4. **Testing First**: Generate tests alongside implementation
5. **Documentation**: Generate docs while context is fresh

### 6.3 Error Prevention

- Always validate inputs at boundaries
- Use explicit timeouts for all network operations
- Log all significant events
- Handle all edge cases explicitly

---

## 7. Prompt Engineering Insights

### 7.1 Effective Prompt Patterns

**Pattern 1: Specification-First**
```
Implement X that satisfies:
1. Requirement A
2. Requirement B
3. Constraint C
```

**Pattern 2: Example-Driven**
```
Create a function that works like:
Input: [example]
Output: [expected]
```

**Pattern 3: Constraint-Bound**
```
Implement X using only Python standard library,
following PEP 8 style guide, with type hints.
```

### 7.2 Prompt Refinement Process

1. **Initial Prompt**: Broad description of goal
2. **Clarification**: Add missing constraints
3. **Iteration**: Refine based on output
4. **Validation**: Verify against requirements

### 7.3 Common Pitfalls Avoided

- Over-specification (let AI make reasonable choices)
- Under-specification (missing critical requirements)
- Ambiguous terminology (be precise)
- Unrealistic expectations (complex systems need iteration)

---

## Appendix: Key Prompts Reference

### A. Architecture Prompts

1. "Design a multi-agent system with HTTP-based communication"
2. "Create a protocol for referee-managed game matches"
3. "Implement token-based authentication between agents"

### B. Implementation Prompts

1. "Create a round-robin tournament scheduler"
2. "Implement pattern-detecting game strategy"
3. "Build a concurrent HTTP server with request handlers"

### C. Quality Prompts

1. "Add comprehensive error handling with error codes"
2. "Create unit tests covering edge cases"
3. "Generate documentation following best practices"

---

## Conclusion

AI-assisted development significantly accelerated the implementation while maintaining code quality. Key success factors:

1. **Clear specifications** from assignment documents
2. **Iterative development** with continuous testing
3. **Comprehensive documentation** generated alongside code
4. **Regular code review** of AI-generated content

The combination of human oversight and AI capability produced a robust, well-documented system that meets all requirements.

---

*Document generated as part of HW7 submission - Even/Odd League Project*
