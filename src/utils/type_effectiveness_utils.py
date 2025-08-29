"""
類型效果工具模組

提供寶可夢類型相剋和傷害計算相關的工具函數。
"""

import math
from typing import Sequence
from poke_env.data import GenData


class TypeEffectivenessHelper:
    """寶可夢類型相剋計算輔助類"""
    
    def __init__(self, gen: int = 9):
        """初始化類型效果輔助類
        
        Args:
            gen: 寶可夢世代
        """
        self._typedata = GenData.from_gen(gen)

    def type_multiplier(self, attack_type, defender_types: Sequence) -> float:
        """計算攻擊類型對防禦類型的傷害倍數
        
        Args:
            attack_type: 攻擊類型
            defender_types: 防禦者類型序列
            
        Returns:
            傷害倍數
        """
        if not attack_type:
            return 1.0
        return attack_type.damage_multiplier(
            *(defender_types or []), type_chart=self._typedata.type_chart
        )


def stab_multiplier(move_type, attacker_types: Sequence, tera_type) -> float:
    """計算同屬性加成倍數 (STAB)
    
    Args:
        move_type: 招式類型
        attacker_types: 攻擊者的類型列表
        tera_type: 太晶化類型
    
    Returns:
        STAB 倍數 (1.0 或 1.5)
    """
    if move_type is None:
        return 1.0
    
    # 簡化的 STAB 邏輯：
    # - 如果太晶化且招式匹配太晶類型 -> 1.5
    # - 否則如果招式匹配任何原始類型 -> 1.5
    # 這不是完美的模擬，但作為穩定的啟發式方法有效。
    if tera_type and move_type == tera_type:
        return 1.5
    if any(t for t in attacker_types if t == move_type):
        return 1.5
    return 1.0


def safe_base_power(move) -> float:
    """安全地獲取招式基礎威力
    
    某些招式有 base_power == None 或 0 (狀態、設置等)
    
    Args:
        move: 招式對象
        
    Returns:
        基礎威力
    """
    return float(getattr(move, "base_power", 0) or 0)


def estimate_damage_score(
    move,
    attacker,
    defender,
    type_helper: TypeEffectivenessHelper,
    consider_tera: bool = False,
    attacker_tera_type=None,
) -> float:
    """預期每回合傷害的單調代理
    
    不是完整的傷害計算；結合基礎威力、STAB 和類型相剋。
    
    Args:
        move: 招式對象
        attacker: 攻擊者
        defender: 防禦者
        type_helper: 類型效果輔助類
        consider_tera: 是否考慮太晶化
        attacker_tera_type: 攻擊者太晶類型
        
    Returns:
        傷害分數
    """
    # 特殊情況：太晶爆發在太晶化時改變類型
    move_type = getattr(move, "type", None)
    move_id = getattr(move, "id", "")
    if consider_tera and attacker_tera_type and move_id == "terablast":
        effective_type = attacker_tera_type
    else:
        effective_type = move_type

    base = safe_base_power(move)
    if base <= 0:
        return 0.0

    defender_types = tuple(getattr(defender, "types", []) or [])
    atk_types = tuple(getattr(attacker, "types", []) or [])

    eff = type_helper.type_multiplier(effective_type, defender_types)
    stab = stab_multiplier(effective_type, atk_types, attacker_tera_type if consider_tera else None)

    # 非常簡單的速度平手獎勵：當相等時偏好更快的攻擊者
    speed_attacker = getattr(attacker, "stats", {}).get("spe", 0) or getattr(attacker, "base_stats", {}).get("spe", 0) or 0
    speed_defender = getattr(defender, "stats", {}).get("spe", 0) or getattr(defender, "base_stats", {}).get("spe", 0) or 0
    speed_bonus = 1.05 if speed_attacker > speed_defender else 1.0

    return base * eff * stab * speed_bonus


def ttk_proxy(damage_score: float) -> float:
    """從標準化傷害分數的時間到擊倒代理
    
    我們通過軟上限將 damage_score -> (0, 1] 映射，然後反轉為 TTK。
    
    Args:
        damage_score: 傷害分數
        
    Returns:
        時間到擊倒代理
    """
    if damage_score <= 0:
        return float("inf")
    
    # 使用軟飽和標準化以保持比例穩定
    normalized = 1.0 - math.exp(-damage_score / 100.0)
    normalized = max(1e-3, min(1.0, normalized))
    return 1.0 / normalized


def advantage_score(our_damage: float, opp_damage: float) -> float:
    """計算優勢分數
    
    Args:
        our_damage: 我們的傷害
        opp_damage: 對手的傷害
    
    Returns:
        優勢分數，越高對我們越有利。保持在有界範圍內。
    """
    if our_damage <= 0 and opp_damage <= 0:
        return 0.0
    return math.tanh((our_damage - opp_damage) / 120.0)
