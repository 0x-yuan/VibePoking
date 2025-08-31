#!/usr/bin/env python3
"""
演示 Minimax 詳細過程輸出
這個腳本展示完整的 minimax 搜索過程，包含 value 評估
"""

import sys
import os
from unittest.mock import Mock

# 添加項目根目錄到路徑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.services.minimax_engine_service import MinimaxEngine, GameState
from src.utils.type_effectiveness_utils import TypeEffectivenessHelper
from src.services.llm_provider.base import StubLLMProvider

def create_realistic_battle():
    """創建現實的戰鬥場景演示"""
    battle = Mock()
    
    # 我方：Starmie (海星星)
    our_pokemon = Mock()
    our_pokemon.species = "Starmie" 
    our_pokemon.current_hp_fraction = 0.85  # 85% HP
    # 創建支持乘法運算的類型 Mock
    water_type = Mock()
    water_type.name = "water"
    water_type.__str__ = lambda: "water"
    water_type.__mul__ = lambda self, other: other
    water_type.__rmul__ = lambda self, other: other
    
    psychic_type = Mock()  
    psychic_type.name = "psychic"
    psychic_type.__str__ = lambda: "psychic"
    psychic_type.__mul__ = lambda self, other: other
    psychic_type.__rmul__ = lambda self, other: other
    
    our_pokemon.types = [water_type, psychic_type]
    our_pokemon.stats = {"hp": 100, "atk": 75, "def": 85, "spa": 100, "spd": 85, "spe": 115}
    our_pokemon.base_stats = our_pokemon.stats
    our_pokemon.boosts = {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0}
    our_pokemon.status = None
    our_pokemon.level = 50
    
    # 對手：Zapdos (閃電鳥)
    opp_pokemon = Mock()
    opp_pokemon.species = "Zapdos"
    opp_pokemon.current_hp_fraction = 0.75  # 75% HP
    # 創建支持乘法運算的類型 Mock
    electric_type = Mock()
    electric_type.name = "electric"
    electric_type.__str__ = lambda: "electric"
    electric_type.__mul__ = lambda self, other: other
    electric_type.__rmul__ = lambda self, other: other
    
    flying_type = Mock()
    flying_type.name = "flying"  
    flying_type.__str__ = lambda: "flying"
    flying_type.__mul__ = lambda self, other: other
    flying_type.__rmul__ = lambda self, other: other
    
    opp_pokemon.types = [electric_type, flying_type]
    opp_pokemon.stats = {"hp": 120, "atk": 90, "def": 85, "spa": 125, "spd": 90, "spe": 100}
    opp_pokemon.base_stats = opp_pokemon.stats
    opp_pokemon.boosts = {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0}
    opp_pokemon.status = None
    opp_pokemon.level = 50
    opp_pokemon.moves = {}  # 空的招式字典
    
    battle.active_pokemon = our_pokemon
    battle.opponent_active_pokemon = opp_pokemon
    
    # 創建可用招式
    def create_type_mock(type_name):
        type_mock = Mock()
        type_mock.name = type_name
        type_mock.__str__ = lambda: type_name
        type_mock.__mul__ = lambda self, other: other
        type_mock.__rmul__ = lambda self, other: other
        return type_mock
    
    blizzard = Mock()
    blizzard.id = "blizzard"
    blizzard.base_power = 110
    blizzard.type = create_type_mock("ice")
    blizzard.category = Mock()
    blizzard.category.name = "special"
    blizzard.priority = 0
    blizzard.accuracy = 70
    
    psychic = Mock()
    psychic.id = "psychic"
    psychic.base_power = 90
    psychic.type = create_type_mock("psychic")
    psychic.category = Mock()
    psychic.category.name = "special"
    psychic.priority = 0
    psychic.accuracy = 100
    
    thunderwave = Mock()
    thunderwave.id = "thunderwave"
    thunderwave.base_power = 0  # 狀態招式
    thunderwave.type = create_type_mock("electric")
    thunderwave.category = Mock()
    thunderwave.category.name = "status"
    thunderwave.priority = 0
    thunderwave.accuracy = 90
    
    recover = Mock()
    recover.id = "recover"
    recover.base_power = 0  # 回復招式
    recover.type = create_type_mock("normal")
    recover.category = Mock()
    recover.category.name = "status"
    recover.priority = 0
    recover.accuracy = 100
    
    battle.available_moves = [blizzard, psychic, thunderwave, recover]
    battle.available_switches = []  # 簡化測試，不考慮切換
    battle.can_tera = False
    battle.turn = 1
    battle._turn_logs = []
    
    return battle

def demo_minimax_process():
    """演示 minimax 搜索的詳細過程"""
    print("🎮 Pokémon 戰鬥 AI - Minimax 決策過程演示")
    print("=" * 80)
    
    # 初始化服務
    type_helper = TypeEffectivenessHelper(gen=1)
    llm_provider = StubLLMProvider()
    
    # 創建 Minimax 引擎 (開啟詳細模式)
    print("🔧 初始化 Minimax 引擎...")
    minimax_engine = MinimaxEngine(
        type_helper=type_helper,
        max_depth=3,  # 使用深度3來展示更多層級
        max_opponent_candidates=2,
        llm_provider=llm_provider,
        verbose=True  # 開啟詳細輸出
    )
    
    # 創建戰鬥場景
    print("⚔️ 設置戰鬥場景...")
    battle = create_realistic_battle()
    
    print(f"   我方: {battle.active_pokemon.species} (HP: {battle.active_pokemon.current_hp_fraction:.0%})")
    print(f"   對手: {battle.opponent_active_pokemon.species} (HP: {battle.opponent_active_pokemon.current_hp_fraction:.0%})")
    
    # 創建動作候選 (基於真實戰鬥場景評分)
    action_candidates = []
    
    # Blizzard - 高威力但命中率低
    action_candidates.append((
        130.0,  # 高威力，對飛行系超效
        battle.available_moves[0],  # blizzard
        {"is_switch": False, "terastallize": False, "priority": 0}
    ))
    
    # Psychic - 穩定輸出
    action_candidates.append((
        85.0,   # 穩定威力，同屬性加成
        battle.available_moves[1],  # psychic
        {"is_switch": False, "terastallize": False, "priority": 0}
    ))
    
    # Thunder Wave - 控制招式
    action_candidates.append((
        40.0,   # 狀態招式價值
        battle.available_moves[2],  # thunderwave
        {"is_switch": False, "terastallize": False, "priority": 0}
    ))
    
    # Recover - 回復招式
    action_candidates.append((
        60.0,   # 回復價值
        battle.available_moves[3],  # recover
        {"is_switch": False, "terastallize": False, "priority": 0}
    ))
    
    print("\n📋 動作候選分析:")
    for i, (score, action, opts) in enumerate(action_candidates):
        move_id = getattr(action, 'id', 'unknown')
        base_power = getattr(action, 'base_power', 0)
        accuracy = getattr(action, 'accuracy', 100)
        print(f"  {i+1}. {move_id:12} | 威力: {base_power:3d} | 命中: {accuracy:3d}% | 評分: {score:5.1f}")
    
    print("\n" + "=" * 80)
    print("🧠 開始 Minimax 深度搜索分析...")
    print("=" * 80)
    
    try:
        # 執行 minimax 搜索
        best_action = minimax_engine.select_best_action(action_candidates, battle)
        
        print("\n" + "=" * 80)
        print("🏆 Minimax 決策完成")
        print("=" * 80)
        
        if best_action:
            action, opts = best_action
            move_name = getattr(action, 'id', 'unknown')
            base_power = getattr(action, 'base_power', 0)
            
            print(f"✨ 最佳選擇: {move_name}")
            print(f"   威力: {base_power}")
            print(f"   類型: {getattr(getattr(action, 'type', None), 'name', 'unknown')}")
            if base_power > 0:
                print(f"   分類: {getattr(getattr(action, 'category', None), 'name', 'unknown')}")
            else:
                print(f"   效果: 狀態/回復招式")
                
        else:
            print("❌ 未找到最佳選擇")
    
    except Exception as e:
        print(f"❌ 搜索過程中發生錯誤: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🔚 演示完成")
    print("   這個輸出展示了完整的 minimax 搜索樹遍歷過程")
    print("   包含每個節點的評估分數、alpha-beta 剪枝和終端狀態評估")

if __name__ == "__main__":
    demo_minimax_process()