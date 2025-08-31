# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

VibePokingAgent is a Pokémon AI agent that combines LLM (Large Language Model) consultation with Minimax algorithm for competitive Pokémon battles. The project uses clean architecture principles with clear separation of concerns across service, component, and utility layers.

## Development Commands

### Running the Application
```bash
# Run main application with Rich UI and interactive menus
uv run python -m src.main

# Run simplified version 
cd src && python main.py
```

### Testing
```bash
# Run all tests
uv run python -m src.tests.test_refactored_modules
```

### Dependencies
The project uses `uv` for dependency management. Key dependencies are defined in `pyproject.toml`:
- `poke-env>=0.10.0` - Pokémon battle environment
- `openai>=1.40.0` - OpenAI API integration
- `langchain` + `langchain-openai` - LLM abstraction layer
- `rich>=13.0.0` - Console UI
- `inquirer>=3.0.0` - Interactive menus
- `pydantic-settings>=2.10.1` - Configuration management

## Architecture Overview

### Layer Structure
- `/src/services/` - Business logic and core algorithms
- `/src/components/` - Main orchestration classes and UI components  
- `/src/utils/` - Shared utilities and helpers
- `/src/config/` - Configuration management
- `/src/tests/` - Test files

### Key Components

**Main Player**: `src/components/pokechamp_player_component.py:PokeChampLLMMinimaxPlayer`
- Inherits from poke-env Player class
- Orchestrates LLM consultation with minimax decision-making
- Implements `choose_move()` method for battle decisions

**LLM Provider System**: `src/services/llm_provider/`
- Abstract base class: `base.py:LLMProvider`
- LangChain implementation: `langchain.py:LangChainLLMProvider` 
- Fallback stub: `base.py:StubLLMProvider` (offline, deterministic)

**Minimax Engine**: `src/services/minimax_engine_service.py:MinimaxEngine`
- Alpha-beta pruned game tree search
- Uses `GameState` class for immutable battle state representation
- Evaluation function based on HP differential and speed advantage

**Move Analysis**: `src/services/move_analysis_service.py:MoveAnalyzer`
- Combines LLM preferences with type effectiveness calculations
- Generates ranked move candidates for minimax search

### Data Flow
1. **Context Assembly** → `prompt_building_service.py` creates structured battle context
2. **LLM Consultation** → Language model provides strategic preferences  
3. **Move Analysis** → Combines LLM bias with type effectiveness scoring
4. **Minimax Search** → Alpha-beta pruned tree search for optimal action
5. **Action Execution** → Converts to poke-env battle orders

## Configuration

### Environment Variables
Required in `.env` file:
- `OPENAI_API_KEY` - OpenAI API key
- `POKEAGENT_NAME` - PokeAgent username  
- `POKEAGENT_PASSWORD` - PokeAgent password

### Settings
Configuration managed through `src/config/settings.py` using Pydantic Settings:
- Server selection (PokeAgent/Localhost)
- Battle format (default: gen1ou)
- Default number of battles

## Code Conventions

- **File Naming**: `snake_case` for all files
- **Function/Variable Naming**: `camelCase` (as noted in README)
- **Source Code Location**: All source code in `/src` directory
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
- **Interactive Menu** (`src/utils/interactive_menu.py`): Inquirer-based battle configuration
- **One-Step Lookahead** (`src/services/one_step_lookahead_service.py`): Battle simulation for context

## Server Configurations

Two server options available:
- **PokeAgentServerConfiguration**: `wss://pokeagentshowdown.com/showdown/websocket`
- **LocalhostServerConfiguration**: `ws://localhost:8000/showdown/websocket`