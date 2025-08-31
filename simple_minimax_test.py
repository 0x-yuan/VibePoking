#!/usr/bin/env python3
"""
簡化版 Minimax 測試，專注於展示詳細過程輸出
"""

import sys
import os
from unittest.mock import Mock

# 添加項目根目錄到路徑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 直接導入需要的類和函數
from src.services.minimax_engine_service import MinimaxEngine, GameState

class SimpleTypeHelper:
    """簡化的類型效果輔助類"""
    def type_multiplier(self, attack_type, defender_types):
        # 返回固定的類型相克倍率
        if str(attack_type) == "electric" and any("flying" in str(t) for t in defender_types):
            return 2.0  # 電系克飛行系
        elif str(attack_type) == "electric" and any("water" in str(t) for t in defender_types):
            return 2.0  # 電系克水系
        return 1.0  # 普通效果

class SimpleLLMProvider:
    """簡化的 LLM 提供者"""
    def generate(self, request):
        return "評估當前局勢較為均衡，我方略有優勢。分數：65"

def create_simple_battle():
    """創建簡化的戰鬥模擬"""
    battle = Mock()
    
    # 我方寶可夢
    our_pokemon = Mock()
    our_pokemon.species = "Pikachu" 
    our_pokemon.current_hp_fraction = 0.8
    our_pokemon.types = ["electric"]
    our_pokemon.stats = {"hp": 100, "atk": 80, "def": 60, "spa": 90, "spd": 70, "spe": 120}
    our_pokemon.base_stats = our_pokemon.stats
    our_pokemon.boosts = {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0}
    our_pokemon.status = None
    our_pokemon.level = 50
    
    # 對手寶可夢
    opp_pokemon = Mock()
    opp_pokemon.species = "Charizard"
    opp_pokemon.current_hp_fraction = 0.6
    opp_pokemon.types = ["fire", "flying"]
    opp_pokemon.stats = {"hp": 110, "atk": 84, "def": 78, "spa": 109, "spd": 85, "spe": 100}
    opp_pokemon.base_stats = opp_pokemon.stats
    opp_pokemon.boosts = {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0}
    opp_pokemon.status = None
    opp_pokemon.level = 50
    opp_pokemon.moves = {}  # 空的招式字典
    
    battle.active_pokemon = our_pokemon
    battle.opponent_active_pokemon = opp_pokemon
    
    # 創建可用招式
    thunderbolt = Mock()
    thunderbolt.id = "thunderbolt"
    thunderbolt.base_power = 90
    thunderbolt.type = "electric"
    thunderbolt.category = Mock()
    thunderbolt.category.name = "special"
    thunderbolt.priority = 0
    thunderbolt.accuracy = 100
    
    quick_attack = Mock()
    quick_attack.id = "quick-attack"
    quick_attack.base_power = 40
    quick_attack.type = "normal"
    quick_attack.category = Mock()
    quick_attack.category.name = "physical"
    quick_attack.priority = 1
    quick_attack.accuracy = 100
    
    battle.available_moves = [thunderbolt, quick_attack]
    battle.available_switches = []  # 沒有可切換的寶可夢，簡化測試
    battle.can_tera = False
    battle.turn = 1
    battle._turn_logs = []
    
    return battle

def test_simple_minimax():
    """測試簡化版 Minimax"""
    print("=== 簡化版 Minimax 詳細過程測試 ===\n")
    
    # 初始化服務
    type_helper = SimpleTypeHelper()
    llm_provider = SimpleLLMProvider()
    
    # 創建 Minimax 引擎 (開啟詳細模式)
    minimax_engine = MinimaxEngine(
        type_helper=type_helper,
        max_depth=2,
        max_opponent_candidates=1,  # 減少對手候選以簡化輸出
        llm_provider=llm_provider,
        verbose=True
    )
    
    # 創建簡化戰鬥
    battle = create_simple_battle()
    
    # 手動創建動作候選 (格式: score, action, options)
    action_candidates = [
        (110.0, battle.available_moves[0], {"is_switch": False, "terastallize": False, "priority": 0}),  # thunderbolt
        (60.0, battle.available_moves[1], {"is_switch": False, "terastallize": False, "priority": 1}),   # quick-attack
    ]
    
    print("動作候選:")
    for i, (score, action, opts) in enumerate(action_candidates):
        print(f"  {i+1}. {getattr(action, 'id', 'unknown')} (威力: {getattr(action, 'base_power', 0)}, 評分: {score:.1f})")
    
    print("\n" + "="*80)
    print("開始 Minimax 搜索...")
    print("="*80 + "\n")
    
    try:
        best_action = minimax_engine.select_best_action(action_candidates, battle)
        
        print("\n" + "="*80)
        print("搜索完成！")
        print("="*80)
        
        if best_action:
            action, opts = best_action
            print(f"🏆 最佳選擇: {getattr(action, 'id', 'unknown')}")
            print(f"   威力: {getattr(action, 'base_power', 0)}")
            print(f"   優先度: {getattr(action, 'priority', 0)}")
        else:
            print("❌ 未找到最佳選擇")
            
    except Exception as e:
        print(f"❌ 搜索過程中發生錯誤: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_simple_minimax()