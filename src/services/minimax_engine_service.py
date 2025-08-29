"""
Minimax 引擎服務模組

提供真正的 minimax 算法執行服務，負責選擇最佳動作的決策邏輯。
"""

from typing import Any, Dict, List, Optional, Tuple

from poke_env.battle import Battle

from ..utils.type_effectiveness_utils import estimate_damage_score
from .opponent_modeling_service import predict_opponent_damage_candidates


class GameState:
    """遊戲狀態類，用於表示棋局中的一個狀態"""
    
    def __init__(self, battle: Battle, our_hp_ratio: float = 1.0, opp_hp_ratio: float = 1.0, depth: int = 0):
        """初始化遊戲狀態
        
        Args:
            battle: 原始戰鬥對象
            our_hp_ratio: 我方血量比例
            opp_hp_ratio: 對手血量比例
            depth: 當前深度
        """
        self.battle = battle
        self.our_hp_ratio = our_hp_ratio
        self.opp_hp_ratio = opp_hp_ratio
        self.depth = depth
        
    def is_terminal(self, max_depth: int) -> bool:
        """檢查是否為終局狀態
        
        Args:
            max_depth: 最大搜索深度
            
        Returns:
            是否為終局狀態
        """
        return (self.depth >= max_depth or 
                self.our_hp_ratio <= 0 or 
                self.opp_hp_ratio <= 0)
    
    def evaluate(self) -> float:
        """評估當前狀態的值
        
        Returns:
            狀態評估值，正值對我方有利，負值對對手有利
        """
        # 如果有一方血量歸零，直接返回勝負結果
        if self.our_hp_ratio <= 0:
            return -1000.0
        if self.opp_hp_ratio <= 0:
            return 1000.0
        
        # 基於血量差的評估
        hp_advantage = (self.our_hp_ratio - self.opp_hp_ratio) * 200.0
        
        # 加入一些基礎的戰鬥狀況評估
        our_pokemon = self.battle.active_pokemon
        opp_pokemon = self.battle.opponent_active_pokemon
        
        if our_pokemon and opp_pokemon:
            # 簡單的速度優勢評估
            our_speed = getattr(our_pokemon, "stats", {}).get("spe", 0) or getattr(our_pokemon, "base_stats", {}).get("spe", 0) or 0
            opp_speed = getattr(opp_pokemon, "stats", {}).get("spe", 0) or getattr(opp_pokemon, "base_stats", {}).get("spe", 0) or 0
            speed_advantage = 50.0 if our_speed > opp_speed else -25.0 if opp_speed > our_speed else 0.0
            
            return hp_advantage + speed_advantage
        
        return hp_advantage


class MinimaxEngine:
    """真正的 Minimax 引擎，使用遞歸搜索樹來選擇最佳動作"""
    
    def __init__(self, type_helper, max_depth: int = 3, max_opponent_candidates: int = 2):
        """初始化 minimax 引擎
        
        Args:
            type_helper: 類型效果輔助類
            max_depth: 最大搜索深度
            max_opponent_candidates: 最大對手候選數量
        """
        self._type_helper = type_helper
        self._max_depth = max_depth
        self._max_opponent_candidates = max_opponent_candidates

    def select_best_action(
        self, 
        action_candidates: List[Tuple[float, Any, Dict[str, bool]]],
        battle
    ) -> Optional[Tuple[Any, Dict[str, bool]]]:
        """使用真正的 minimax 算法選擇最佳動作
        
        Args:
            action_candidates: 動作候選列表，每個包含 (分數, 動作, 選項)
            battle: 戰鬥對象
            
        Returns:
            最佳動作和選項，如果沒有候選則返回 None
        """
        if not action_candidates:
            return None

        initial_state = GameState(battle)
        best_score = -float("inf")
        best_action: Optional[Tuple[Any, Dict[str, bool]]] = None
        
        # 對每個可能的行動進行 minimax 評估
        for move_score, mv, opts in action_candidates:
            # 創建執行這個動作後的新狀態
            new_state = self._apply_our_action(initial_state, move_score, mv, opts)
            
            # 進行 minimax 搜索（對手回合，所以是 min 節點）
            score = self._minimax(new_state, self._max_depth - 1, False, -float("inf"), float("inf"))
            
            if score > best_score:
                best_score = score
                best_action = (mv, opts)

        return best_action

    def _minimax(self, state: GameState, depth: int, is_maximizing: bool, alpha: float, beta: float) -> float:
        """遞歸 minimax 算法實現，包含 alpha-beta 剪枝
        
        Args:
            state: 當前遊戲狀態
            depth: 剩餘搜索深度
            is_maximizing: 是否為最大化玩家（我方）
            alpha: alpha 值（最大化玩家的最佳保證值）
            beta: beta 值（最小化玩家的最佳保證值）
            
        Returns:
            當前狀態的評估值
        """
        # 終局檢查
        if state.is_terminal(self._max_depth) or depth <= 0:
            return state.evaluate()
        
        if is_maximizing:
            # 我方回合 - 最大化
            max_eval = -float("inf")
            
            # 獲取我方可能的行動
            our_actions = self._get_our_possible_actions(state)
            
            for action_data in our_actions:
                move_score, mv, opts = action_data
                new_state = self._apply_our_action(state, move_score, mv, opts)
                eval_score = self._minimax(new_state, depth - 1, False, alpha, beta)
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                
                # Alpha-beta 剪枝
                if beta <= alpha:
                    break
                    
            return max_eval
        else:
            # 對手回合 - 最小化
            min_eval = float("inf")
            
            # 獲取對手可能的行動
            opp_actions = self._get_opponent_possible_actions(state)
            
            for action_damage in opp_actions:
                new_state = self._apply_opponent_action(state, action_damage)
                eval_score = self._minimax(new_state, depth - 1, True, alpha, beta)
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                
                # Alpha-beta 剪枝
                if beta <= alpha:
                    break
                    
            return min_eval

    def _get_our_possible_actions(self, state: GameState) -> List[Tuple[float, Any, Dict[str, bool]]]:
        """獲取我方在當前狀態下的可能行動
        
        Args:
            state: 當前遊戲狀態
            
        Returns:
            可能行動的列表
        """
        # 簡化：只考慮當前可用的招式
        battle = state.battle
        our_pokemon = battle.active_pokemon
        opp_pokemon = battle.opponent_active_pokemon
        
        if not our_pokemon or not opp_pokemon:
            return []
        
        actions = []
        available_moves = list(battle.available_moves or [])
        
        for mv in available_moves:
            # 計算招式的基礎分數
            base_score = estimate_damage_score(mv, our_pokemon, opp_pokemon, self._type_helper, False, None)
            actions.append((base_score, mv, {"terastallize": False}))
            
            # 如果可以太晶化，也考慮太晶化版本
            if getattr(battle, "can_tera", False):
                tera_type = getattr(our_pokemon, "tera_type", None)
                if tera_type:
                    tera_score = estimate_damage_score(mv, our_pokemon, opp_pokemon, self._type_helper, True, tera_type)
                    actions.append((tera_score, mv, {"terastallize": True}))
        
        return actions

    def _get_opponent_possible_actions(self, state: GameState) -> List[float]:
        """獲取對手在當前狀態下的可能行動傷害值
        
        Args:
            state: 當前遊戲狀態
            
        Returns:
            對手可能行動的傷害值列表
        """
        opp_candidates = predict_opponent_damage_candidates(
            state.battle, self._type_helper, max_candidates=self._max_opponent_candidates
        )
        return [damage for _, damage in opp_candidates] or [0.0]

    def _apply_our_action(self, state: GameState, move_score: float, mv: Any, opts: Dict[str, bool]) -> GameState:
        """應用我方行動後創建新狀態
        
        Args:
            state: 當前狀態
            move_score: 招式傷害分數
            mv: 招式對象
            opts: 招式選項（如太晶化）
            
        Returns:
            新的遊戲狀態
        """
        # 估算對對手造成的傷害（簡化計算）
        damage_ratio = min(move_score / 300.0, 1.0)  # 假設 300 是一個強力攻擊的標準
        new_opp_hp = max(0.0, state.opp_hp_ratio - damage_ratio)
        
        return GameState(
            state.battle,
            state.our_hp_ratio,
            new_opp_hp,
            state.depth + 1
        )

    def _apply_opponent_action(self, state: GameState, damage_score: float) -> GameState:
        """應用對手行動後創建新狀態
        
        Args:
            state: 當前狀態
            damage_score: 對手的傷害分數
            
        Returns:
            新的遊戲狀態
        """
        # 估算對我方造成的傷害（簡化計算）
        damage_ratio = min(damage_score / 300.0, 1.0)
        new_our_hp = max(0.0, state.our_hp_ratio - damage_ratio)
        
        return GameState(
            state.battle,
            new_our_hp,
            state.opp_hp_ratio,
            state.depth + 1
        )
