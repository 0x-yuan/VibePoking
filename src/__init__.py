"""
VibePokingAgent 主模組

整合所有組件和服務的主要入口點。
"""

# 導出主要組件
from .components.pokechamp_player_component import PokeChampLLMMinimaxPlayer
from .components.teambuilder_component import (
    create_teambuilder,
    CustomTeamBuilder,
    RandomTeamFromPool
)

# 導出服務
from .services.llm_provider.base import (
    LLMProvider,
    StubLLMProvider,
    LLMRequest
)
from .services.llm_provider.langchain import LangChainLLMProvider

# 導出工具
from .utils.console_manager import console_manager
from .utils.interactive_menu import interactive_menu

# 導出主要功能
__all__ = [
    # 組件
    "PokeChampLLMMinimaxPlayer",
    "create_teambuilder",
    "CustomTeamBuilder",
    "RandomTeamFromPool",
    
    # 服務
    "LLMProvider",
    "StubLLMProvider",
    "LangChainLLMProvider",
    "LLMRequest",
    
    # 工具
    "console_manager",
    "interactive_menu",
]

__version__ = "1.0.0"
