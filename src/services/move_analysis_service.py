"""
招式分析服務模組

提供招式評分和選擇相關的服務，包括 LLM 偏好整合和太晶化考慮。
"""

from typing import List, Tuple, Dict, Any
from ..utils.type_effectiveness_utils import estimate_damage_score, safe_base_power


class MoveAnalyzer:
    """招式分析器，負責評分和選擇最佳招式"""
    
    def __init__(self, type_helper, max_action_candidates: int = 3):
        """初始化招式分析器
        
        Args:
            type_helper: 類型效果輔助類
            max_action_candidates: 最大動作候選數量
        """
        self._type_helper = type_helper
        self._max_action_candidates = max_action_candidates

    def analyze_moves(
        self, 
        battle, 
        llm_preferences: set, 
        llm_switch_preferences: set,
        prefers_strongest: bool,
        consider_tera: bool = False
    ) -> List[Tuple[float, Any, Dict[str, bool]]]:
        """分析可用動作（招式和切換）並返回評分後的候選列表
        
        Args:
            battle: 戰鬥對象
            llm_preferences: LLM 偏好的招式 ID 集合
            llm_switch_preferences: LLM 偏好的切換寶可夢集合
            prefers_strongest: 是否偏好最強招式
            consider_tera: 是否考慮太晶化
        
        Returns:
            評分後的動作候選列表，每個包含 (分數, 動作, 選項)
        """
        our = battle.active_pokemon
        opp = battle.opponent_active_pokemon
        if our is None or opp is None:
            return []

        tera_type = getattr(our, "tera_type", None)
        available_moves = list(battle.available_moves or [])
        available_switches = list(battle.available_switches or [])
        
        max_bp = max((safe_base_power(mv) for mv in available_moves), default=0.0)
        
        scored_actions: List[Tuple[float, Any, Dict[str, bool]]] = []
        
        # 分析招式
        for mv in available_moves:
            mv_id = getattr(mv, "id", "")
            base_score = estimate_damage_score(mv, our, opp, self._type_helper, False, None)
            
            # LLM 引導的偏見 (小且安全的倍數)
            bias = self._calculate_move_bias(mv_id, llm_preferences, prefers_strongest, safe_base_power(mv), max_bp)
            
            scored_actions.append((base_score * bias, mv, {"terastallize": False, "is_switch": False}))
            
            if consider_tera:
                tera_score = estimate_damage_score(mv, our, opp, self._type_helper, True, tera_type)
                bias_tera = self._calculate_tera_bias(mv_id, llm_preferences, bias)
                scored_actions.append((tera_score * bias_tera, mv, {"terastallize": True, "is_switch": False}))
        
        # 分析切換（特別是當沒有招式可用時）
        if not available_moves or len(scored_actions) == 0:
            for pokemon in available_switches:
                pokemon_species = getattr(pokemon, "species", "").lower()
                base_switch_score = self._calculate_switch_score(pokemon, our, opp)
                switch_bias = self._calculate_switch_bias(pokemon_species, llm_switch_preferences)
                scored_actions.append((base_switch_score * switch_bias, pokemon, {"terastallize": False, "is_switch": True}))

        scored_actions.sort(key=lambda x: -x[0])
        return scored_actions[:self._max_action_candidates]

    def _calculate_move_bias(
        self, 
        move_id: str, 
        llm_preferences: set, 
        prefers_strongest: bool, 
        move_power: float, 
        max_power: float
    ) -> float:
        """計算招式的偏見倍數
        
        Args:
            move_id: 招式 ID
            llm_preferences: LLM 偏好的招式 ID 集合
            prefers_strongest: 是否偏好最強招式
            move_power: 招式威力
            max_power: 最大威力
        
        Returns:
            偏見倍數
        """
        bias = 1.0
        
        if move_id in llm_preferences:
            bias *= 1.08
            
        if prefers_strongest and move_power >= max_power:
            bias *= 1.05
            
        return bias

    def _calculate_tera_bias(self, move_id: str, llm_preferences: set, base_bias: float) -> float:
        """計算太晶化招式的偏見倍數
        
        Args:
            move_id: 招式 ID
            llm_preferences: LLM 偏好的招式 ID 集合
            base_bias: 基礎偏見倍數
        
        Returns:
            太晶化偏見倍數
        """
        bias_tera = base_bias
        
        if move_id == "terablast" and "terablast" in llm_preferences:
            bias_tera *= 1.10
            
        return bias_tera

    def _calculate_switch_score(self, pokemon, current_pokemon, opponent) -> float:
        """計算切換寶可夢的基礎分數
        
        Args:
            pokemon: 要切換的寶可夢
            current_pokemon: 當前寶可夢
            opponent: 對手寶可夢
        
        Returns:
            切換分數
        """
        # 基本的切換評分邏輯
        base_score = 50.0  # 基礎切換分數
        
        # 考慮血量
        if hasattr(pokemon, 'current_hp_fraction'):
            hp_fraction = pokemon.current_hp_fraction
            base_score *= (0.5 + 0.5 * hp_fraction)  # HP越高分數越高
        
        # 考慮與當前寶可夢的差異（避免無意義切換）
        if hasattr(current_pokemon, 'current_hp_fraction') and hasattr(pokemon, 'current_hp_fraction'):
            if pokemon.current_hp_fraction > current_pokemon.current_hp_fraction:
                base_score *= 1.2  # 切換到更健康的寶可夢
        
        # 計算類型優勢
        type_advantage_score = self._calculate_type_matchup_score(pokemon, current_pokemon, opponent)
        base_score *= type_advantage_score
        
        return base_score

    def _calculate_type_matchup_score(self, switch_pokemon, current_pokemon, opponent) -> float:
        """計算切換寶可夢相對於當前寶可夢的類型匹配分數
        
        Args:
            switch_pokemon: 要切換的寶可夢
            current_pokemon: 當前寶可夢
            opponent: 對手寶可夢
        
        Returns:
            類型匹配分數倍數
        """
        if not (hasattr(opponent, 'types') and hasattr(switch_pokemon, 'types') and hasattr(current_pokemon, 'types')):
            return 1.0
        
        opponent_types = tuple(getattr(opponent, 'types', []) or [])
        switch_types = tuple(getattr(switch_pokemon, 'types', []) or [])
        current_types = tuple(getattr(current_pokemon, 'types', []) or [])
        
        if not opponent_types or not switch_types or not current_types:
            return 1.0
        
        # 計算對手對切換寶可夢的攻擊效果
        switch_defensive_score = 0.0
        current_defensive_score = 0.0
        
        # 假設對手有常見類型的招式
        for opp_type in opponent_types:
            # 對手攻擊切換寶可夢的效果
            switch_effectiveness = self._type_helper.type_multiplier(opp_type, switch_types)
            current_effectiveness = self._type_helper.type_multiplier(opp_type, current_types)
            
            switch_defensive_score += switch_effectiveness
            current_defensive_score += current_effectiveness
        
        # 計算切換寶可夢對對手的攻擊效果
        switch_offensive_score = 0.0
        current_offensive_score = 0.0
        
        for switch_type in switch_types:
            switch_offensive_score += self._type_helper.type_multiplier(switch_type, opponent_types)
        
        for current_type in current_types:
            current_offensive_score += self._type_helper.type_multiplier(current_type, opponent_types)
        
        # 綜合評估：切換寶可夢相對於當前寶可夢的優勢
        # 防禦優勢：受到傷害越少越好（效果倍數越低越好）
        defensive_improvement = current_defensive_score - switch_defensive_score
        # 攻擊優勢：造成傷害越多越好（效果倍數越高越好）
        offensive_improvement = switch_offensive_score - current_offensive_score
        
        # 計算總體改善分數
        total_improvement = defensive_improvement * 0.6 + offensive_improvement * 0.4  # 防禦稍微重要一些
        
        # 將改善分數轉換為倍數
        if total_improvement > 0.5:
            return 1.4  # 顯著優勢
        elif total_improvement > 0:
            return 1.2  # 小幅優勢
        elif total_improvement > -0.5:
            return 1.0  # 相近
        else:
            return 0.8  # 不利切換

    def _calculate_switch_bias(self, pokemon_species: str, llm_switch_preferences: set) -> float:
        """計算切換寶可夢的偏見倍數
        
        Args:
            pokemon_species: 寶可夢物種名稱
            llm_switch_preferences: LLM 偏好的切換寶可夢集合
        
        Returns:
            切換偏見倍數
        """
        bias = 1.0
        
        if pokemon_species in llm_switch_preferences:
            bias *= 1.15  # LLM推薦的切換給予更高權重
        
        return bias
