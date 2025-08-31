"""
回合順序管理器
處理速度計算和行動順序決定
"""

from typing import Tuple, List, Dict, Optional
from dataclasses import dataclass
from enum import Enum


class ActionType(Enum):
    MOVE = "move"
    SWITCH = "switch"


@dataclass
class BattleAction:
    """戰鬥行動"""
    action_type: ActionType
    pokemon_id: str  # 執行行動的寶可夢ID
    move_or_switch: any  # 招式對象或換寶可夢對象
    priority: int = 0
    is_our_action: bool = True


class TurnOrderManager:
    """回合順序管理器"""
    
    def __init__(self):
        self.trick_room_active = False
    
    def determine_action_order(self, our_action: BattleAction, opp_action: BattleAction, 
                              our_pokemon, opp_pokemon) -> List[BattleAction]:
        """
        決定雙方行動的執行順序
        
        Returns:
            按執行順序排列的行動列表
        """
        
        # 1. 換寶可夢總是優先於招式 (除非對手也在換寶可夢)
        if our_action.action_type == ActionType.SWITCH and opp_action.action_type != ActionType.SWITCH:
            return [our_action, opp_action]
        elif opp_action.action_type == ActionType.SWITCH and our_action.action_type != ActionType.SWITCH:
            return [opp_action, our_action]
        elif our_action.action_type == ActionType.SWITCH and opp_action.action_type == ActionType.SWITCH:
            # 雙方都換寶可夢，根據速度決定
            our_speed = self._get_effective_speed(our_pokemon)
            opp_speed = self._get_effective_speed(opp_pokemon)
            
            if our_speed > opp_speed:
                return [our_action, opp_action]
            else:
                return [opp_action, our_action]
        
        # 2. 都是招式，按優先度和速度排序
        return self._order_moves(our_action, opp_action, our_pokemon, opp_pokemon)
    
    def _order_moves(self, our_action: BattleAction, opp_action: BattleAction,
                     our_pokemon, opp_pokemon) -> List[BattleAction]:
        """按招式優先度和速度排序"""
        
        our_priority = getattr(our_action.move_or_switch, 'priority', 0) or 0
        opp_priority = getattr(opp_action.move_or_switch, 'priority', 0) or 0
        
        # 優先度不同，高優先度先出手
        if our_priority > opp_priority:
            return [our_action, opp_action]
        elif opp_priority > our_priority:
            return [opp_action, our_action]
        
        # 優先度相同，比較速度
        our_speed = self._get_effective_speed(our_pokemon)
        opp_speed = self._get_effective_speed(opp_pokemon)
        
        # 欺騙空間反轉速度順序
        if self.trick_room_active:
            if our_speed < opp_speed:
                return [our_action, opp_action]
            else:
                return [opp_action, our_action]
        else:
            if our_speed > opp_speed:
                return [our_action, opp_action]
            else:
                return [opp_action, our_action]
    
    def _get_effective_speed(self, pokemon) -> float:
        """計算有效速度（考慮能力變化和狀態異常）"""
        try:
            # 基礎速度
            base_speed = getattr(pokemon, 'stats', {}).get('spe', 85) or \
                        getattr(pokemon, 'base_stats', {}).get('spe', 85)
            
            # 能力變化
            speed_boost = getattr(pokemon, 'boosts', {}).get('spe', 0)
            speed_multiplier = self._get_stat_multiplier(speed_boost)
            
            effective_speed = base_speed * speed_multiplier
            
            # 麻痺狀態速度減半
            if hasattr(pokemon, 'status') and str(pokemon.status) == 'par':
                effective_speed *= 0.5
            
            # 順風/逆風等場地效果 (簡化處理)
            # TODO: 可以根據實際場地效果調整
            
            return effective_speed
            
        except Exception:
            return 85.0  # 默認速度
    
    def _get_stat_multiplier(self, boost: int) -> float:
        """根據能力等級變化計算倍率"""
        if boost == 0:
            return 1.0
        elif boost > 0:
            return (2 + boost) / 2
        else:
            return 2 / (2 - boost)
    
    def simulate_turn_execution(self, action_order: List[BattleAction], 
                               our_pokemon, opp_pokemon) -> Dict:
        """
        模擬回合執行過程
        
        Returns:
            回合結果信息
        """
        turn_result = {
            "our_damage_taken": 0.0,
            "opp_damage_taken": 0.0,
            "our_fainted": False,
            "opp_fainted": False,
            "status_changes": {},
            "execution_order": []
        }
        
        our_hp = getattr(our_pokemon, 'current_hp_fraction', 1.0)
        opp_hp = getattr(opp_pokemon, 'current_hp_fraction', 1.0)
        
        for action in action_order:
            if action.is_our_action:
                # 我方行動
                if action.action_type == ActionType.MOVE:
                    # 模擬招式效果
                    damage = self._simulate_move_damage(action.move_or_switch, our_pokemon, opp_pokemon)
                    opp_hp -= damage
                    turn_result["opp_damage_taken"] += damage
                    
                    if opp_hp <= 0:
                        turn_result["opp_fainted"] = True
                        break  # 對手倒下，回合結束
                        
                elif action.action_type == ActionType.SWITCH:
                    # 換寶可夢無直接傷害
                    pass
                    
                turn_result["execution_order"].append(f"我方：{action.action_type.value}")
                
            else:
                # 對手行動
                if action.action_type == ActionType.MOVE:
                    # 簡化的對手攻擊模擬
                    damage = self._simulate_opponent_move_damage(opp_pokemon, our_pokemon)
                    our_hp -= damage
                    turn_result["our_damage_taken"] += damage
                    
                    if our_hp <= 0:
                        turn_result["our_fainted"] = True
                        break  # 我方倒下，回合結束
                        
                elif action.action_type == ActionType.SWITCH:
                    # 對手換寶可夢
                    pass
                    
                turn_result["execution_order"].append(f"對手：{action.action_type.value}")
        
        return turn_result
    
    def _simulate_move_damage(self, move, attacker, defender) -> float:
        """簡化的招式傷害模擬"""
        try:
            base_power = getattr(move, 'base_power', 80) or 80
            # 非常簡化的傷害計算
            damage_ratio = min(0.6, base_power / 150.0)
            return damage_ratio
        except Exception:
            return 0.2  # 默認傷害
    
    def _simulate_opponent_move_damage(self, attacker, defender) -> float:
        """簡化的對手招式傷害模擬"""
        # 由於不知道對手具體使用什麼招式，使用平均值
        return 0.25  # 假設對手平均能造成25%傷害
    
    def get_speed_advantage_score(self, our_pokemon, opp_pokemon) -> float:
        """獲取速度優勢評分"""
        our_speed = self._get_effective_speed(our_pokemon)
        opp_speed = self._get_effective_speed(opp_pokemon)
        
        if our_speed > opp_speed:
            advantage = min(50.0, (our_speed - opp_speed) / 2.0)
            return advantage
        elif opp_speed > our_speed:
            disadvantage = max(-30.0, -(opp_speed - our_speed) / 3.0)
            return disadvantage
        else:
            return 0.0