# VibePokingAgent - AI Pokemon Battle System

An intelligent Pokemon AI agent that combines LLM (Large Language Model) strategic analysis with Minimax algorithm optimization for competitive Pokemon battles. Built with Clean Architecture principles and designed for rapid experimentation and analysis.

## 🚀 Quick Start

### Running Battles
```bash
# Basic usage - 3 battles against human players
python main.py

# 5 battles with GPT-4 strategic analysis
python main.py --battles 5 --model gpt-4

# Quick test with GPT-3.5 Turbo
python main.py --battles 3 --model gpt-3.5-turbo

# View previous battle analysis
python main.py --analysis
```

### Configuration
Create `.env` file with:
```
OPENAI_API_KEY=your_openai_key
SHOWDOWN_USERNAME=your_username  
SHOWDOWN_PASSWORD=your_password
```

## 🏗️ Architecture Principles

### Clean Architecture Design
- **Services Layer** (`src/services/`) - Business logic and core algorithms
- **Components Layer** (`src/components/`) - Main orchestration and UI
- **Utils Layer** (`src/utils/`) - Shared utilities and helpers  
- **Config Layer** (`src/config/`) - Configuration management

### SOLID Principles Implementation
- **Single Responsibility** - Each module has one clear purpose
- **Open/Closed** - Easy to extend LLM providers and algorithms
- **Dependency Inversion** - High-level modules depend on abstractions
- **Interface Segregation** - Small, focused interfaces

## 📁 Project Structure

```
VibePokingAgent/
├── main.py                       # 🎯 Main entry point
├── src/                          # 📦 Source code
│   ├── components/               # 🔧 Core components
│   │   ├── pokechamp_player_component.py  # Main AI player
│   │   └── teambuilder_component.py       # Team building logic
│   ├── services/                 # ⚙️ Business logic services
│   │   ├── llm_provider/         # 🧠 LLM abstraction layer
│   │   ├── minimax_engine_service.py      # 🌳 Alpha-Beta search
│   │   ├── move_analysis_service.py       # 🎯 Move scoring
│   │   ├── prompt_building_service.py     # 📝 LLM prompt generation
│   │   └── opponent_modeling_service.py   # 🤖 Opponent prediction
│   ├── utils/                    # 🛠️ Shared utilities
│   │   ├── detailed_battle_recorder.py    # 📊 Comprehensive logging
│   │   ├── battle_logger.py              # 📋 Summary logging  
│   │   ├── type_effectiveness_utils.py   # ⚔️ Type calculations
│   │   ├── damage_calculator.py          # 🧮 Precise damage formulas
│   │   └── console_manager.py            # 🖥️ Rich UI output
│   └── config/                   # ⚙️ Configuration
│       └── settings.py           # 📋 Pydantic settings
├── records/                      # 📊 Detailed battle records (JSON)
├── logs/                         # 📈 Battle summaries (CSV)
├── examples/                     # 📚 Reference implementations
└── pyproject.toml               # 📦 Dependencies
```

## ⚡ Core Systems

### Dual-Engine Decision Making
- **LLM Strategic Layer** - Provides tactical preferences and situational analysis
- **Minimax Optimization** - Alpha-Beta pruned search for optimal move selection
- **Hybrid Intelligence** - Combines human-like intuition with mathematical precision

### Recording & Analysis
- **📊 Detailed JSON Records** - Complete battle traces with decision processes
- **📈 CSV Summaries** - Quick statistics and win rate tracking
- **🔍 LLM Interaction Logs** - Full prompt/response analysis

## 🎮 Usage Examples

### Command Line Interface
```bash
# Basic battles (3 battles with StubLLM)  
python main.py

# Extended testing with GPT-4
python main.py --battles 10 --model gpt-4

# Quick competitive test with GPT-3.5
python main.py --battles 5 --model gpt-3.5-turbo

# Different battle format
python main.py --battles 3 --format gen8ou

# Analyze previous results
python main.py --analysis
```

### Programmatic Usage
```python
from src.components.pokechamp_player_component import PokeChampLLMMinimaxPlayer
from src.services.llm_provider.langchain import LangChainLLMProvider
from src.components.teambuilder_component import CustomTeamBuilder

# Create AI player with OpenAI integration
player = PokeChampLLMMinimaxPlayer(
    llm_provider=LangChainLLMProvider(),
    team=CustomTeamBuilder(your_team_string),
    account_configuration=AccountConfiguration(username, password)
)

# Battle against humans on ladder
await player.ladder(5)
```

### Battle Analysis
```bash
# View battle summaries
python view_battle_results.py

# Examine detailed battle records
ls records/  # JSON files with complete battle traces
```

## 🏆 Performance Results

### Current Win Rate Statistics
- **vs Random AI**: 100% (2/2 battles) - Baseline validation ✅
- **vs Human Players**: 25% (3/12 battles) - Real competitive performance 🎯
- **Average Battle Length**: 29.9 turns against humans

### Notable Opponents Defeated
- Human strategic players (`PAC-BH-G1Boss`, `PAC-BH-SmogSwitch`)
- ML-based AI systems (`PAC-MM-SynRLV0`, `PAC-MM-SmallILFA`)

## 🚀 Key Features

### Strategic Intelligence
- **LLM Integration** - OpenAI GPT-4 or offline StubLLM for strategic decisions
- **Minimax Search** - 3-depth Alpha-Beta pruned game tree exploration  
- **Type Effectiveness** - Precise damage calculations with status effects
- **Opponent Modeling** - Predicts human and AI opponent strategies

### Advanced Recording
- **Turn-by-Turn Analysis** - Complete decision traces for every battle
- **LLM Interaction Logs** - Full prompt engineering and response analysis
- **Performance Metrics** - Decision times, search efficiency, strategic patterns
- **Team Configuration Tracking** - Complete Pokemon stats and movesets

### Production Ready
- **Real Server Integration** - Connects to Pokemon Showdown ladder system
- **Robust Error Handling** - Graceful fallbacks for network and LLM failures
- **Clean Architecture** - Modular design for easy experimentation
- **Comprehensive Logging** - Both summary statistics and detailed battle traces

## 📦 Dependencies

Core dependencies (see `pyproject.toml`):
- `poke-env>=0.10.0` - Pokemon battle environment and server integration
- `openai>=1.40.0` - OpenAI API integration for strategic analysis
- `langchain` + `langchain-openai` - LLM abstraction layer
- `rich>=13.0.0` - Beautiful console output and battle visualization
- `pydantic-settings>=2.10.1` - Configuration management

## 🔬 Research & Development

### Experiment with Different Strategies
```bash
# Compare different AI models
python main.py --model stub --battles 5        # Offline heuristics
python main.py --model gpt-4 --battles 5       # GPT-4 strategic analysis
python main.py --model gpt-3.5-turbo --battles 5  # GPT-3.5 analysis

# Test different battle formats  
python main.py --format gen8ou --battles 3 --model gpt-4
python main.py --format gen1ou --battles 3 --model stub
```

### Analyze AI Decision Patterns
- **JSON Battle Records** - Complete decision trees and search processes
- **LLM Prompt Analysis** - Understand how AI interprets battle situations  
- **Performance Metrics** - Optimize search depth and candidate evaluation

## 🎯 Development Workflow

### Code Standards
- **Clean Architecture** - Dependency inversion and separation of concerns
- **English Comments** - All documentation and comments in English
- **Type Safety** - Pydantic models and type hints throughout
- **Error Resilience** - Comprehensive exception handling and fallbacks
