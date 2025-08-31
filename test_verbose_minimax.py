#!/usr/bin/env python3
"""
測試 Minimax 詳細過程輸出
用於分析包含 value 評估的 minimax 搜索過程
"""

import sys
import os
from unittest.mock import Mock, MagicMock

# 添加項目根目錄到路徑
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

try:
    from src.services.minimax_engine_service import MinimaxEngine, GameState
    from src.utils.type_effectiveness_utils import TypeEffectivenessHelper
    from src.services.llm_provider.base import StubLLMProvider
    IMPORTS_OK = True
except ImportError as e:
    print(f"導入錯誤: {e}")
    print("創建簡化版本測試...")
    IMPORTS_OK = False

def create_mock_pokemon(species: str, hp_ratio: float = 1.0, types=None, moves=None):
    """創建模擬寶可夢對象"""
    if types is None:
        types = ["normal"]
    if moves is None:
        moves = ["tackle"]
    
    pokemon = Mock()
    pokemon.species = species
    pokemon.current_hp_fraction = hp_ratio
    # Create proper type mocks that support arithmetic operations
    type_mocks = []
    for t in types:
        type_mock = Mock()
        type_mock.name = t
        type_mock.__str__ = lambda self=t: self
        type_mock.__repr__ = lambda self=t: f"<Type: {self}>"
        type_mocks.append(type_mock)
    pokemon.types = type_mocks
    pokemon.stats = {"hp": 100, "atk": 100, "def": 100, "spa": 100, "spd": 100, "spe": 100}
    pokemon.base_stats = pokemon.stats
    pokemon.boosts = {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0}
    pokemon.status = None
    pokemon.level = 50
    
    # 模擬招式
    mock_moves = {}
    for move_name in moves:
        move = Mock()
        move.id = move_name
        move.base_power = 80
        move.type = Mock(name="normal")
        move.category = Mock()
        move.category.name = "physical"
        move.priority = 0
        move.accuracy = 100
        mock_moves[move_name] = move
    
    pokemon.moves = mock_moves
    return pokemon

def create_mock_battle():
    """創建模擬戰鬥對象"""
    battle = Mock()
    
    # 創建我方和對手寶可夢
    our_pokemon = create_mock_pokemon("Pikachu", 0.8, ["electric"], ["thunderbolt", "quick-attack"])
    opp_pokemon = create_mock_pokemon("Charizard", 0.6, ["fire", "flying"], ["flamethrower", "air-slash"])
    
    battle.active_pokemon = our_pokemon
    battle.opponent_active_pokemon = opp_pokemon
    
    # 可用招式
    available_moves = []
    for move_name in ["thunderbolt", "quick-attack"]:
        move = Mock()
        move.id = move_name
        move.base_power = 90 if move_name == "thunderbolt" else 40
        move.type = Mock(name="electric")
        move.category = Mock()
        move.category.name = "special" if move_name == "thunderbolt" else "physical"
        move.priority = 1 if move_name == "quick-attack" else 0
        move.accuracy = 100
        available_moves.append(move)
    
    battle.available_moves = available_moves
    
    # 可切換寶可夢
    switch_pokemon = create_mock_pokemon("Blastoise", 1.0, ["water"], ["surf", "ice-beam"])
    battle.available_switches = [switch_pokemon]
    
    # 其他戰鬥資訊
    battle.can_tera = True
    battle.turn = 1
    battle._turn_logs = []
    
    return battle

def test_verbose_minimax():
    """測試詳細 minimax 輸出"""
    print("=== 測試 Minimax 詳細過程輸出 ===\n")
    
    if not IMPORTS_OK:
        print("無法導入必要模組，停止測試")
        return
    
    # 初始化服務
    type_helper = TypeEffectivenessHelper(gen=9)
    llm_provider = StubLLMProvider()
    
    # 創建 Minimax 引擎 (開啟詳細模式)
    minimax_engine = MinimaxEngine(
        type_helper=type_helper,
        max_depth=2,  # 使用較小深度便於分析
        max_opponent_candidates=2,
        llm_provider=llm_provider,
        verbose=True  # 開啟詳細輸出
    )
    
    # 創建模擬戰鬥
    battle = create_mock_battle()
    
    # 創建動作候選 (格式: score, action, options)
    action_candidates = []
    
    # 添加招式候選
    for move in battle.available_moves:
        score = getattr(move, 'base_power', 0) + 20.0  # 基礎評分
        action_candidates.append((
            score,  # 分數
            move,   # 動作
            {       # 選項
                "is_switch": False,
                "terastallize": False,
                "priority": getattr(move, 'priority', 0)
            }
        ))
    
    # 添加切換候選
    for pokemon in battle.available_switches:
        score = 50.0  # 切換基礎評分
        action_candidates.append((
            score,    # 分數
            pokemon,  # 動作
            {         # 選項
                "is_switch": True,
                "terastallize": False,
                "priority": 6  # 切換優先度較高
            }
        ))
    
    print(f"動作候選數量: {len(action_candidates)}")
    for i, (score, action, opts) in enumerate(action_candidates):
        if opts.get("is_switch"):
            print(f"  {i+1}. 切換到 {getattr(action, 'species', 'unknown')} (評分: {score:.1f})")
        else:
            print(f"  {i+1}. 使用招式 {getattr(action, 'id', 'unknown')} (威力: {getattr(action, 'base_power', 0)}, 評分: {score:.1f})")
    
    print("\n" + "="*60)
    print("開始 Minimax 搜索...")
    print("="*60 + "\n")
    
    # 執行 minimax 搜索
    try:
        best_action = minimax_engine.select_best_action(action_candidates, battle)
        
        print("\n" + "="*60)
        print("搜索結果:")
        print("="*60)
        
        if best_action:
            action, opts = best_action
            if opts.get("is_switch"):
                print(f"最佳選擇: 切換到 {getattr(action, 'species', 'unknown')}")
            else:
                print(f"最佳選擇: 使用招式 {getattr(action, 'id', 'unknown')}")
        else:
            print("未找到最佳選擇")
            
    except Exception as e:
        print(f"搜索過程中發生錯誤: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_verbose_minimax()