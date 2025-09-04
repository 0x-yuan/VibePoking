# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

VibePokingAgent is a Pokémon AI agent that combines LLM (Large Language Model) strategic analysis with Minimax algorithm optimization for competitive Pokémon battles. The project is built with Clean Architecture principles and designed for rapid experimentation and analysis against real human opponents on Pokemon Showdown.

## Development Commands

### Running the Application
```bash
# Basic usage - 3 battles against human players
uv run python main.py

# 5 battles with GPT-4 strategic analysis
uv run python main.py --battles 5 --model gpt-4

# Quick test with GPT-3.5 Turbo
uv run python main.py --battles 3 --model gpt-3.5-turbo

# View previous battle analysis
uv run python main.py --analysis
```

### Testing
```bash
# Run all tests
uv run python -m src.tests.test_refactored_modules

# Test against real players (development)
uv run python test_real_players.py custom 10 false
```

### Dependencies
The project uses `uv` for dependency management. Key dependencies are defined in `pyproject.toml`:
- `poke-env>=0.10.0` - Pokemon battle environment and server integration
- `openai>=1.40.0` - OpenAI API integration for strategic analysis
- `langchain` + `langchain-openai` - LLM abstraction layer
- `rich>=13.0.0` - Beautiful console output and battle visualization
- `pydantic-settings>=2.10.1` - Configuration management

## Architecture Overview

### Layer Structure
- `/src/services/` - Business logic and core algorithms
- `/src/components/` - Main orchestration classes and UI components  
- `/src/utils/` - Shared utilities and helpers
- `/src/config/` - Configuration management
- `/src/tests/` - Test files

### Core Systems

**Dual-Engine Decision Making**:
- **LLM Strategic Layer** - Provides tactical preferences and situational analysis
- **Minimax Optimization** - Alpha-Beta pruned search for optimal move selection
- **Hybrid Intelligence** - Combines human-like intuition with mathematical precision

**Key Components**:

**Main Player**: `src/components/pokechamp_player_component.py:PokeChampLLMMinimaxPlayer`
- Inherits from poke-env Player class
- Orchestrates LLM consultation with minimax decision-making
- Implements `choose_move()` method for battle decisions
- Integrates comprehensive battle recording

**LLM Provider System**: `src/services/llm_provider/`
- Abstract base class: `base.py:LLMProvider`
- LangChain implementation: `langchain.py:LangChainLLMProvider` 
- Fallback stub: `base.py:StubLLMProvider` (offline, deterministic)

**Minimax Engine**: `src/services/minimax_engine_service.py:MinimaxEngine`
- Alpha-beta pruned game tree search (3-depth)
- Uses `GameState` class for immutable battle state representation
- Evaluation function based on HP differential and speed advantage

**Move Analysis**: `src/services/move_analysis_service.py:MoveAnalyzer`
- Combines LLM preferences with type effectiveness calculations
- Generates ranked move candidates for minimax search

**Battle Recording**: `src/utils/detailed_battle_recorder.py:DetailedBattleRecorder`
- Comprehensive turn-by-turn analysis with decision processes
- LLM interaction logs with full prompt/response analysis
- Complete battle traces saved to records/ directory

### Data Flow
1. **Context Assembly** → `prompt_building_service.py` creates structured battle context
2. **LLM Consultation** → Language model provides strategic preferences  
3. **Move Analysis** → Combines LLM bias with type effectiveness scoring
4. **Minimax Search** → Alpha-beta pruned tree search for optimal action
5. **Action Execution** → Converts to poke-env battle orders
6. **Battle Recording** → Detailed logging of decisions, LLM interactions, and outcomes

## Configuration

### Environment Variables
Required in `.env` file:
- `OPENAI_API_KEY` - OpenAI API key (for GPT models)
- `SHOWDOWN_USERNAME` - Pokemon Showdown username  
- `SHOWDOWN_PASSWORD` - Pokemon Showdown password

### Settings
Configuration managed through `src/config/settings.py` using Pydantic Settings:
- Always connects to PokeAgent server (`wss://pokeagentshowdown.com/showdown/websocket`)
- Battle format (default: gen1ou)
- Maximum concurrent battles (default: 0)
- Model selection via CLI (gpt-4, gpt-3.5-turbo, gpt-4-turbo, stub)

## Code Conventions

- **File Naming**: `snake_case` for all files
- **Function/Variable Naming**: `camelCase` (as noted in README)
- **Source Code Location**: All source code in `/src` directory
- **Comments**: English comments and documentation throughout
- **Documentation**: Every function must have docstring
- **Function Length**: Maximum 30 lines per function
- **Nesting Depth**: Avoid more than 3 levels of nesting

## Architecture Patterns

- **Strategy Pattern**: Pluggable LLM providers and team builders
- **Facade Pattern**: Main player component coordinates complex subsystems
- **Dependency Injection**: Services injected into main player component
- **Clean Architecture**: Clear separation with dependency inversion
- **Factory Pattern**: Team builder creation with multiple strategies

## Key Integration Points

- **TypeEffectivenessHelper** (`src/utils/type_effectiveness_utils.py`): Shared across all damage calculations
- **Console Manager** (`src/utils/console_manager.py`): Rich-based UI for battle visualization
- **Battle Logger** (`src/utils/battle_logger.py`): CSV summary logging for win rate tracking
- **Detailed Battle Recorder** (`src/utils/detailed_battle_recorder.py`): Comprehensive JSON battle records
- **One-Step Lookahead** (`src/services/one_step_lookahead_service.py`): Battle simulation for context

## Performance Results

### Current Win Rate Statistics
- **vs Random AI**: 100% (2/2 battles) - Baseline validation ✅
- **vs Human Players**: 25% (3/12 battles) - Real competitive performance 🎯
- **Average Battle Length**: 29.9 turns against humans

### Battle Analysis
- **📊 Detailed JSON Records** - Complete battle traces with decision processes
- **📈 CSV Summaries** - Quick statistics and win rate tracking
- **🔍 LLM Interaction Logs** - Full prompt/response analysis

## Server Configuration

**Always uses PokeAgent server**: `wss://pokeagentshowdown.com/showdown/websocket`
- Connects to real Pokemon Showdown ladder for human opponents
- Requires valid credentials in `.env` file
- Production-ready integration with error handling and reconnection