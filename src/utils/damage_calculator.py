"""
精確的寶可夢傷害計算工具
實現基於第一世代的完整傷害公式
"""

import math
import random
from typing import Optional, Tuple, Dict, List
from dataclasses import dataclass
from enum import Enum


class MoveCategory(Enum):
    PHYSICAL = "physical"
    SPECIAL = "special"  
    STATUS = "status"


@dataclass
class Move:
    """招式信息"""
    name: str
    base_power: int
    type: str
    category: MoveCategory
    priority: int = 0
    accuracy: int = 100
    critical_ratio: int = 24  # 1/24 機率會心一擊 (第一世代)
    effect: Optional[str] = None
    
    @classmethod
    def from_poke_env_move(cls, poke_env_move):
        """從 poke-env 的 Move 對象創建"""
        return cls(
            name=getattr(poke_env_move, 'id', str(poke_env_move)),
            base_power=getattr(poke_env_move, 'base_power', 0) or 0,
            type=str(getattr(poke_env_move, 'type', 'normal')),
            category=MoveCategory.PHYSICAL if getattr(poke_env_move, 'category', None) and 
                    str(poke_env_move.category).lower() == 'physical' else MoveCategory.SPECIAL,
            priority=getattr(poke_env_move, 'priority', 0) or 0,
            accuracy=getattr(poke_env_move, 'accuracy', 100) or 100
        )


@dataclass
class PokemonStats:
    """寶可夢數值"""
    hp: int
    atk: int
    def_: int  # 避免與 Python 關鍵字衝突
    spa: int
    spd: int
    spe: int
    level: int = 50
    
    def get_boosted_stat(self, stat_name: str, boost: int) -> int:
        """獲取能力變化後的數值"""
        base_stat = getattr(self, stat_name)
        if stat_name == 'def_':
            stat_name = 'def'
            
        multiplier = max(2/8, min(8/2, (2 + max(boost, 0)) / (2 + max(-boost, 0))))
        return int(base_stat * multiplier)


@dataclass  
class BattleConditions:
    """戰鬥條件"""
    weather: Optional[str] = None
    terrain: Optional[str] = None
    light_screen: bool = False
    reflect: bool = False
    critical_hit: bool = False
    
    
class DamageCalculator:
    """精確的傷害計算器"""
    
    # 第一世代類型相克表 (簡化版)
    TYPE_CHART = {
        # 格式: (攻擊類型, 防禦類型): 倍率
        ('fire', 'grass'): 2.0,
        ('fire', 'ice'): 2.0,
        ('fire', 'bug'): 2.0,
        ('fire', 'steel'): 2.0,
        ('fire', 'water'): 0.5,
        ('fire', 'fire'): 0.5,
        ('fire', 'rock'): 0.5,
        ('fire', 'dragon'): 0.5,
        
        ('water', 'fire'): 2.0,
        ('water', 'ground'): 2.0,
        ('water', 'rock'): 2.0,
        ('water', 'water'): 0.5,
        ('water', 'grass'): 0.5,
        ('water', 'dragon'): 0.5,
        
        ('grass', 'water'): 2.0,
        ('grass', 'ground'): 2.0,
        ('grass', 'rock'): 2.0,
        ('grass', 'fire'): 0.5,
        ('grass', 'grass'): 0.5,
        ('grass', 'poison'): 0.5,
        ('grass', 'flying'): 0.5,
        ('grass', 'bug'): 0.5,
        ('grass', 'dragon'): 0.5,
        ('grass', 'steel'): 0.5,
        
        ('electric', 'water'): 2.0,
        ('electric', 'flying'): 2.0,
        ('electric', 'electric'): 0.5,
        ('electric', 'grass'): 0.5,
        ('electric', 'dragon'): 0.5,
        ('electric', 'ground'): 0.0,
        
        ('ice', 'grass'): 2.0,
        ('ice', 'ground'): 2.0,
        ('ice', 'flying'): 2.0,
        ('ice', 'dragon'): 2.0,
        ('ice', 'water'): 0.5,
        ('ice', 'ice'): 0.5,
        ('ice', 'steel'): 0.5,
        ('ice', 'fire'): 0.5,
        
        ('fighting', 'normal'): 2.0,
        ('fighting', 'ice'): 2.0,
        ('fighting', 'rock'): 2.0,
        ('fighting', 'dark'): 2.0,
        ('fighting', 'steel'): 2.0,
        ('fighting', 'poison'): 0.5,
        ('fighting', 'flying'): 0.5,
        ('fighting', 'psychic'): 0.5,
        ('fighting', 'bug'): 0.5,
        ('fighting', 'fairy'): 0.5,
        ('fighting', 'ghost'): 0.0,
        
        # 可以繼續添加更多...
    }
    
    def __init__(self):
        pass
        
    def calculate_damage(
        self,
        move: Move,
        attacker_stats: PokemonStats,
        defender_stats: PokemonStats,
        attacker_types: List[str],
        defender_types: List[str],
        attacker_boosts: Dict[str, int],
        defender_boosts: Dict[str, int],
        conditions: BattleConditions,
        attacker_status: Optional[str] = None,
        defender_status: Optional[str] = None
    ) -> Tuple[int, int]:  # 返回 (最小傷害, 最大傷害)
        """
        計算精確傷害範圍
        
        基於第一世代寶可夢傷害公式:
        Damage = ((2*Level+10)/250) * (Attack/Defense) * BasePower * Modifiers + 2
        """
        
        # 0. 狀態招式不造成傷害
        if move.category == MoveCategory.STATUS or move.base_power == 0:
            return (0, 0)
        
        # 1. 基礎數值
        level = attacker_stats.level
        base_power = move.base_power
        
        # 2. 攻擊力和防禦力
        if move.category == MoveCategory.PHYSICAL:
            attack_stat = attacker_stats.get_boosted_stat('atk', attacker_boosts.get('atk', 0))
            defense_stat = defender_stats.get_boosted_stat('def_', defender_boosts.get('def', 0))
        else:  # SPECIAL
            attack_stat = attacker_stats.get_boosted_stat('spa', attacker_boosts.get('spa', 0))
            defense_stat = defender_stats.get_boosted_stat('spd', defender_boosts.get('spd', 0))
        
        # 3. 燒傷狀態降低物理攻擊力
        if attacker_status == 'brn' and move.category == MoveCategory.PHYSICAL:
            attack_stat = int(attack_stat * 0.5)
        
        # 4. 光牆/反射壁
        if move.category == MoveCategory.PHYSICAL and conditions.reflect:
            defense_stat = int(defense_stat * 2)
        elif move.category == MoveCategory.SPECIAL and conditions.light_screen:
            defense_stat = int(defense_stat * 2)
            
        # 5. 基礎傷害計算
        base_damage = ((2 * level + 10) / 250) * (attack_stat / defense_stat) * base_power + 2
        
        # 6. 同屬性加成 (STAB)
        stab_multiplier = 1.0
        if move.type.lower() in [t.lower() for t in attacker_types]:
            stab_multiplier = 1.5
        
        # 7. 類型相克
        type_effectiveness = self.get_type_effectiveness(move.type, defender_types)
        
        # 8. 會心一擊
        critical_multiplier = 2.0 if conditions.critical_hit else 1.0
        
        # 9. 天氣修正
        weather_multiplier = self.get_weather_multiplier(move.type, conditions.weather)
        
        # 10. 計算最終傷害
        final_damage = base_damage * stab_multiplier * type_effectiveness * critical_multiplier * weather_multiplier
        
        # 11. 隨機係數 (85% - 100%)
        min_damage = int(final_damage * 0.85)
        max_damage = int(final_damage * 1.0)
        
        # 12. 至少造成 1 點傷害 (如果不是無效)
        if type_effectiveness > 0:
            min_damage = max(1, min_damage)
            max_damage = max(1, max_damage)
        
        return (min_damage, max_damage)
    
    def get_type_effectiveness(self, move_type: str, defender_types: List[str]) -> float:
        """計算類型相克倍率"""
        multiplier = 1.0
        
        for defender_type in defender_types:
            key = (move_type.lower(), defender_type.lower())
            if key in self.TYPE_CHART:
                multiplier *= self.TYPE_CHART[key]
        
        return multiplier
    
    def get_weather_multiplier(self, move_type: str, weather: Optional[str]) -> float:
        """計算天氣修正"""
        if not weather:
            return 1.0
            
        weather = weather.lower()
        move_type = move_type.lower()
        
        if weather == 'sun':
            if move_type == 'fire':
                return 1.5
            elif move_type == 'water':
                return 0.5
        elif weather == 'rain':
            if move_type == 'water':
                return 1.5
            elif move_type == 'fire':
                return 0.5
        
        return 1.0
    
    def calculate_damage_percentage(
        self,
        damage_range: Tuple[int, int],
        defender_hp: int
    ) -> Tuple[float, float]:
        """計算傷害百分比"""
        min_damage, max_damage = damage_range
        min_percent = min_damage / defender_hp
        max_percent = max_damage / defender_hp
        return (min_percent, max_percent)
    
    def estimate_ko_probability(
        self,
        move: Move,
        attacker_stats: PokemonStats,
        defender_stats: PokemonStats,
        attacker_types: List[str],
        defender_types: List[str],
        attacker_boosts: Dict[str, int],
        defender_boosts: Dict[str, int],
        conditions: BattleConditions,
        defender_current_hp: int,
        attacker_status: Optional[str] = None,
        defender_status: Optional[str] = None
    ) -> float:
        """估算擊倒機率"""
        
        # 計算正常傷害
        normal_damage = self.calculate_damage(
            move, attacker_stats, defender_stats, attacker_types, defender_types,
            attacker_boosts, defender_boosts, conditions, attacker_status, defender_status
        )
        
        # 計算會心一擊傷害
        crit_conditions = BattleConditions(
            weather=conditions.weather,
            terrain=conditions.terrain,
            light_screen=conditions.light_screen,
            reflect=conditions.reflect,
            critical_hit=True
        )
        
        crit_damage = self.calculate_damage(
            move, attacker_stats, defender_stats, attacker_types, defender_types,
            attacker_boosts, defender_boosts, crit_conditions, attacker_status, defender_status
        )
        
        # 會心一擊機率 (第一世代: 1/24)
        crit_rate = 1/24
        
        # 正常攻擊的擊倒機率
        normal_ko_prob = 1.0 if normal_damage[0] >= defender_current_hp else 0.0
        if normal_damage[0] < defender_current_hp <= normal_damage[1]:
            # 在傷害範圍內，計算隨機擊倒機率
            normal_ko_prob = (normal_damage[1] - defender_current_hp + 1) / (normal_damage[1] - normal_damage[0] + 1)
        
        # 會心一擊的擊倒機率
        crit_ko_prob = 1.0 if crit_damage[0] >= defender_current_hp else 0.0
        if crit_damage[0] < defender_current_hp <= crit_damage[1]:
            crit_ko_prob = (crit_damage[1] - defender_current_hp + 1) / (crit_damage[1] - crit_damage[0] + 1)
        
        # 總體擊倒機率
        total_ko_prob = (1 - crit_rate) * normal_ko_prob + crit_rate * crit_ko_prob
        
        return min(1.0, total_ko_prob)
    
    def get_average_damage(self, damage_range: Tuple[int, int]) -> float:
        """獲取平均傷害"""
        min_dmg, max_dmg = damage_range
        return (min_dmg + max_dmg) / 2.0


# 便利函數
def create_pokemon_from_poke_env(pokemon) -> Tuple[PokemonStats, List[str]]:
    """從 poke-env Pokemon 對象創建我們的數據結構"""
    stats_dict = getattr(pokemon, 'stats', {}) or getattr(pokemon, 'base_stats', {})
    
    stats = PokemonStats(
        hp=stats_dict.get('hp', 100),
        atk=stats_dict.get('atk', 100),
        def_=stats_dict.get('def', 100),
        spa=stats_dict.get('spa', 100),
        spd=stats_dict.get('spd', 100),
        spe=stats_dict.get('spe', 100),
        level=getattr(pokemon, 'level', 50)
    )
    
    types = [str(t) for t in getattr(pokemon, 'types', [])]
    
    return stats, types