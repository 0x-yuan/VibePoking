"""
一步前瞻模擬服務

提供基於啟發式傷害分數的單回合（一步）結果預估：
- 對每個可用招式，估計本回合後雙方 HP 比例
- 簡化處理行動順序（以速度為主），忽略細節如優先度/命中/附加效果

說明：這裡的傷害強度使用 `estimate_damage_score`，並以固定分母做標準化，
與 `MinimaxEngine` 的簡化一致，使得分數能映射為 0-100% 的 HP 變化範圍。
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from poke_env.battle import Battle

from ..utils.type_effectiveness_utils import (
    TypeEffectivenessHelper,
    estimate_damage_score,
)
from .opponent_modeling_service import predict_opponent_damage_candidates


_DAMAGE_NORMALIZER = 300.0  # 與 MinimaxEngine 中的一致，約略代表強力一擊


def _get_speed(pokemon: Any) -> int:
    if pokemon is None:
        return 0
    # 盡力從可能存在的屬性中讀取速度
    return (
        (getattr(pokemon, "stats", {}) or {}).get("spe", 0)
        or (getattr(pokemon, "base_stats", {}) or {}).get("spe", 0)
        or 0
    )


def _score_to_ratio(score: float) -> float:
    if score <= 0:
        return 0.0
    return min(score / _DAMAGE_NORMALIZER, 1.0)


def simulate_one_step_for_moves(
    battle: Battle,
    type_helper: TypeEffectivenessHelper,
    max_opp_candidates: int = 2,
) -> List[Dict[str, Any]]:
    """對每個可用招式做一步模擬，返回結構化結果列表。

    Returns: List of dicts with fields:
        - move_id: str
        - acts_first: bool
        - our_hp_after: float (0..1)
        - opp_hp_after: float (0..1)
        - our_damage_ratio: float (0..1)
        - opp_damage_ratio: float (0..1)
    """
    our = battle.active_pokemon
    opp = battle.opponent_active_pokemon
    if our is None or opp is None:
        return []

    our_hp = float(getattr(our, "current_hp_fraction", 1.0) or 0.0)
    opp_hp = float(getattr(opp, "current_hp_fraction", 1.0) or 0.0)

    our_speed = _get_speed(our)
    opp_speed = _get_speed(opp)
    we_act_first = our_speed >= opp_speed  # 平速時偏向我方先動（簡化）

    # 對手候選行動：選取『最傷』作為保守估計
    opp_candidates = predict_opponent_damage_candidates(
        battle, type_helper, max_candidates=max_opp_candidates
    )
    opp_best_damage_score = max((d for _, d in opp_candidates), default=0.0)
    opp_damage_ratio = _score_to_ratio(opp_best_damage_score)

    results: List[Dict[str, Any]] = []
    for mv in list(battle.available_moves or []):
        mv_id = getattr(mv, "id", "move")
        our_damage_score = estimate_damage_score(mv, our, opp, type_helper)
        our_damage_ratio = _score_to_ratio(our_damage_score)

        # 依據行動順序模擬
        if we_act_first:
            opp_hp_after = max(0.0, opp_hp - our_damage_ratio)
            our_hp_after = our_hp if opp_hp_after <= 0 else max(0.0, our_hp - opp_damage_ratio)
        else:
            our_hp_after = max(0.0, our_hp - opp_damage_ratio)
            opp_hp_after = opp_hp if our_hp_after <= 0 else max(0.0, opp_hp - our_damage_ratio)

        results.append(
            {
                "move_id": mv_id,
                "acts_first": we_act_first,
                "our_hp_after": our_hp_after,
                "opp_hp_after": opp_hp_after,
                "our_damage_ratio": our_damage_ratio,
                "opp_damage_ratio": opp_damage_ratio,
            }
        )

    return results


def build_one_step_lookahead_summary(
    battle: Battle, type_helper: TypeEffectivenessHelper | None = None
) -> str:
    """為提示文組裝一步前瞻的易讀摘要。"""
    if type_helper is None:
        type_helper = TypeEffectivenessHelper(gen=9)

    rows = simulate_one_step_for_moves(battle, type_helper)
    if not rows:
        return "(no moves to simulate)"

    lines: List[str] = []
    for r in rows:
        move_id = r["move_id"]
        us_after = int(round(r["our_hp_after"] * 100))
        opp_after = int(round(r["opp_hp_after"] * 100))
        order = "first" if r["acts_first"] else "second"
        lines.append(
            f"- {move_id}: act {order}; our HP ~{us_after}%, opp HP ~{opp_after}%"
        )
    return "\n".join(lines)


