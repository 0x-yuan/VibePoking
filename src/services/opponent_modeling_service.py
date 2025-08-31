"""
對手建模服務模組

提供對手行為預測相關的服務，包括招式預測和傷害評估。
"""

from ..utils.type_effectiveness_utils import TypeEffectivenessHelper, estimate_damage_score
from poke_env.battle import Battle


def predict_opponent_damage_candidates(
    battle: Battle,
    type_helper: TypeEffectivenessHelper,
    max_candidates: int = 2,
) -> list[tuple[str, float]]:
    """返回對手可能招式的 (標籤, 傷害分數) 小集合
    
    如果我們觀察到招式，使用它們；否則製造 STAB 樣式的佔位符。
    
    Args:
        battle: 戰鬥對象
        type_helper: 類型效果輔助類
        max_candidates: 最大候選數量
    
    Returns:
        對手可能招式的列表，每個包含 (標籤, 傷害分數)
    """
    opp = battle.opponent_active_pokemon
    us = battle.active_pokemon
    if opp is None or us is None:
        return [("unknown", 0.0)]

    opp_moves = getattr(opp, "moves", {})
    if hasattr(opp_moves, 'values'):
        observed = list(opp_moves.values() or [])
    elif isinstance(opp_moves, list):
        observed = opp_moves
    else:
        observed = []
    if observed:
        scored = []
        for mv in observed:
            dmg = estimate_damage_score(mv, opp, us, type_helper)
            scored.append((getattr(mv, "id", "opp_move"), dmg))
        scored.sort(key=lambda x: -x[1])
        return scored[:max_candidates]

    # 還沒有觀察到招式：假設兩個通用 STAB 候選，威力約 80
    candidates = []
    for t in (getattr(opp, "types", []) or []):
        if t is None:
            continue
        # 製造一個 80 BP 的 STAB
        fake = type("FakeMove", (), {"id": f"stab_{getattr(t, 'name', 'type')}", "type": t, "base_power": 80})
        dmg = estimate_damage_score(fake, opp, us, type_helper)
        candidates.append((fake.id, dmg))

    if not candidates:
        return [("neutral_60", 60.0)]

    candidates.sort(key=lambda x: -x[1])
    return candidates[:max_candidates]
