"""
Minimax 引擎服務模組

提供真正的 minimax 算法執行服務，負責選擇最佳動作的決策邏輯。
"""

from typing import Any, Dict, List, Optional, Tuple

from poke_env.battle import Battle

from ..utils.type_effectiveness_utils import estimate_damage_score, TypeEffectivenessHelper
from ..utils.damage_calculator import DamageCalculator, Move, PokemonStats, BattleConditions, create_pokemon_from_poke_env
from ..utils.turn_order_manager import TurnOrderManager, BattleAction, ActionType
from .opponent_modeling_service import predict_opponent_damage_candidates
from .llm_provider.base import LLMProvider, LLMRequest


class GameState:
    """遊戲狀態類，用於表示棋局中的一個狀態"""
    
    def __init__(self, battle: Battle, our_hp_ratio: float = 1.0, opp_hp_ratio: float = 1.0, depth: int = 0, llm_provider: Optional[LLMProvider] = None):
        """初始化遊戲狀態
        
        Args:
            battle: 原始戰鬥對象
            our_hp_ratio: 我方血量比例
            opp_hp_ratio: 對手血量比例
            depth: 當前深度
            llm_provider: LLM 提供者用於智能評估
        """
        self.battle = battle
        self.our_hp_ratio = our_hp_ratio
        self.opp_hp_ratio = opp_hp_ratio
        self.depth = depth
        self.llm_provider = llm_provider
        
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
            return -1000.0 - (self.opp_hp_ratio * 100.0)  # 對手剩餘血量越多越不利
        if self.opp_hp_ratio <= 0:
            return 1000.0 + (self.our_hp_ratio * 100.0)   # 我方剩餘血量越多越有利
        
        our_pokemon = self.battle.active_pokemon
        opp_pokemon = self.battle.opponent_active_pokemon
        
        if not our_pokemon or not opp_pokemon:
            # 基礎血量差評估
            return (self.our_hp_ratio - self.opp_hp_ratio) * 200.0
        
        total_score = 0.0
        
        # 1. 血量優勢 (權重: 40%)
        hp_advantage = (self.our_hp_ratio - self.opp_hp_ratio) * 200.0
        total_score += hp_advantage * 0.4
        
        # 2. 速度優勢 (權重: 15%)
        our_speed = self._get_pokemon_speed(our_pokemon)
        opp_speed = self._get_pokemon_speed(opp_pokemon)
        
        # 確保速度值不為 None
        our_speed = our_speed if our_speed is not None else 85
        opp_speed = opp_speed if opp_speed is not None else 85
        
        if our_speed > opp_speed:
            speed_bonus = 50.0 * (1.0 + min((our_speed - opp_speed) / 100.0, 0.5))
        elif opp_speed > our_speed:
            speed_bonus = -25.0 * (1.0 + min((opp_speed - our_speed) / 100.0, 0.5))
        else:
            speed_bonus = 0.0
        total_score += speed_bonus * 0.15
        
        # 3. 類型優勢評估 (權重: 20%)
        type_advantage = self._evaluate_type_matchup(our_pokemon, opp_pokemon)
        total_score += type_advantage * 0.2
        
        # 4. 狀態異常影響 (權重: 15%)
        status_score = self._evaluate_status_conditions(our_pokemon, opp_pokemon)
        total_score += status_score * 0.15
        
        # 5. 攻防能力值比較 (權重: 10%)
        stats_advantage = self._evaluate_stats_advantage(our_pokemon, opp_pokemon)
        total_score += stats_advantage * 0.1
        
        return total_score
    
    def _get_pokemon_speed(self, pokemon) -> int:
        """安全地獲取寶可夢的速度值"""
        if hasattr(pokemon, 'stats') and pokemon.stats and 'spe' in pokemon.stats:
            speed = pokemon.stats['spe']
            if speed is not None:
                return int(speed)
        elif hasattr(pokemon, 'base_stats') and pokemon.base_stats and 'spe' in pokemon.base_stats:
            speed = pokemon.base_stats['spe']
            if speed is not None:
                return int(speed)
        return 85  # 預設值
    
    def _evaluate_type_matchup(self, our_pokemon, opp_pokemon) -> float:
        """評估類型相剋關係"""
        if not hasattr(self.battle, '_type_helper'):
            return 0.0
            
        try:
            our_types = getattr(our_pokemon, 'types', [])
            opp_types = getattr(opp_pokemon, 'types', [])
            
            # 計算我方對對手的類型優勢
            our_advantage = 1.0
            opp_advantage = 1.0
            
            # 檢查每種類型組合的相剋關係
            for our_type in our_types:
                multiplier = our_type.damage_multiplier(*opp_types) if our_type else 1.0
                our_advantage *= multiplier
                
            for opp_type in opp_types:
                multiplier = opp_type.damage_multiplier(*our_types) if opp_type else 1.0
                opp_advantage *= multiplier
            
            # 轉換為評分 (-100 到 +100)
            if our_advantage > opp_advantage:
                return min(100.0, (our_advantage - 1.0) * 60.0)
            elif opp_advantage > our_advantage:
                return max(-100.0, -(opp_advantage - 1.0) * 60.0)
            else:
                return 0.0
                
        except Exception:
            return 0.0
    
    def _evaluate_status_conditions(self, our_pokemon, opp_pokemon) -> float:
        """評估狀態異常的影響"""
        score = 0.0
        
        # 我方狀態異常的負面影響
        our_status = getattr(our_pokemon, 'status', None)
        if our_status:
            if str(our_status) in ['slp', 'frz']:  # 睡眠、冰凍 - 嚴重
                score -= 80.0
            elif str(our_status) in ['par', 'brn']:  # 麻痺、燒傷 - 中等
                score -= 40.0
            elif str(our_status) == 'psn':  # 中毒 - 輕微
                score -= 20.0
        
        # 對手狀態異常的正面影響
        opp_status = getattr(opp_pokemon, 'status', None)
        if opp_status:
            if str(opp_status) in ['slp', 'frz']:  # 睡眠、冰凍 - 有利
                score += 80.0
            elif str(opp_status) in ['par', 'brn']:  # 麻痺、燒傷 - 較有利
                score += 40.0
            elif str(opp_status) == 'psn':  # 中毒 - 略有利
                score += 20.0
        
        return score
    
    def _evaluate_stats_advantage(self, our_pokemon, opp_pokemon) -> float:
        """評估能力值優勢"""
        try:
            our_stats = getattr(our_pokemon, 'stats', None) or getattr(our_pokemon, 'base_stats', {})
            opp_stats = getattr(opp_pokemon, 'stats', None) or getattr(opp_pokemon, 'base_stats', {})
            
            if not our_stats or not opp_stats:
                return 0.0
            
            # 計算攻擊力差異 (物理 + 特殊)
            our_atk = our_stats.get('atk', 85) + our_stats.get('spa', 85)
            opp_atk = opp_stats.get('atk', 85) + opp_stats.get('spa', 85)
            
            # 計算防禦力差異 (物理 + 特殊)
            our_def = our_stats.get('def', 85) + our_stats.get('spd', 85)
            opp_def = opp_stats.get('def', 85) + opp_stats.get('spd', 85)
            
            # 綜合評估: 攻擊優勢 - 對手防禦優勢
            atk_advantage = (our_atk - opp_def) / 10.0
            def_advantage = (our_def - opp_atk) / 10.0
            
            return (atk_advantage + def_advantage) / 2.0
            
        except Exception:
            return 0.0


class MinimaxEngine:
    """真正的 Minimax 引擎，使用遞歸搜索樹來選擇最佳動作"""
    
    def __init__(self, type_helper: TypeEffectivenessHelper, max_depth: int = 3, max_opponent_candidates: int = 2, llm_provider: Optional[LLMProvider] = None, verbose: bool = False):
        """初始化 minimax 引擎
        
        Args:
            type_helper: 類型效果輔助類
            max_depth: 最大搜索深度
            max_opponent_candidates: 最大對手候選數量
            llm_provider: LLM 提供者用於智能評估
            verbose: 是否輸出詳細的搜索過程
        """
        self._type_helper = type_helper
        self._max_depth = max_depth
        self._max_opponent_candidates = max_opponent_candidates
        self._llm_provider = llm_provider
        self._damage_calculator = DamageCalculator()  # 精確傷害計算器
        self._turn_order_manager = TurnOrderManager()  # 回合順序管理器
        self._verbose = verbose
        self._node_counter = 0  # 節點計數器
        self._evaluation_cache = {}  # 評估緩存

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

        # 重置搜索狀態
        self._node_counter = 0
        self._evaluation_cache.clear()
        
        if self._verbose:
            print(f"\n🌳 開始 Minimax 搜索 (最大深度: {self._max_depth})")
            print("=" * 80)
            
            # 顯示初始狀態
            our_pokemon = battle.active_pokemon
            opp_pokemon = battle.opponent_active_pokemon
            our_hp = getattr(our_pokemon, 'current_hp_fraction', 0) if our_pokemon else 0
            opp_hp = getattr(opp_pokemon, 'current_hp_fraction', 0) if opp_pokemon else 0
            
            print(f"📊 初始狀態:")
            print(f"   我方: {getattr(our_pokemon, 'species', 'Unknown')} (HP: {our_hp:.1%})")
            print(f"   對手: {getattr(opp_pokemon, 'species', 'Unknown')} (HP: {opp_hp:.1%})")
            print(f"   可選動作: {len(action_candidates)} 個")
            print()

        initial_state = GameState(battle, llm_provider=self._llm_provider)
        best_score = -float("inf")
        best_action: Optional[Tuple[Any, Dict[str, bool]]] = None
        best_action_name = "None"
        
        # 對每個可能的行動進行 minimax 評估
        for i, (move_score, mv, opts) in enumerate(action_candidates):
            action_name = self._get_action_name(mv, opts)
            
            if self._verbose:
                print(f"🎯 評估動作 {i+1}/{len(action_candidates)}: {action_name}")
                print(f"   初始分數: {move_score:.1f}")
            
            # 創建執行這個動作後的新狀態
            new_state = self._apply_our_action(initial_state, move_score, mv, opts)
            
            # 進行 minimax 搜索（對手回合，所以是 min 節點）
            if self._verbose:
                print(f"   🔍 開始 Minimax 搜索...")
                
            score = self._minimax(new_state, self._max_depth - 1, False, -float("inf"), float("inf"), depth_level=1, action_name=action_name)
            
            if self._verbose:
                print(f"   📈 最終評估分數: {score:.2f}")
                if score > best_score:
                    print(f"   🌟 新的最佳動作! (之前最佳: {best_score:.2f})")
                print()
            
            if score > best_score:
                best_score = score
                best_action = (mv, opts)
                best_action_name = action_name

        if self._verbose:
            print("=" * 80)
            print(f"🏆 最終決策結果:")
            print(f"   最佳動作: {best_action_name}")
            print(f"   最佳分數: {best_score:.2f}")
            print(f"   搜索節點數: {self._node_counter}")
            print()

        return best_action

    def _minimax(self, state: GameState, depth: int, is_maximizing: bool, alpha: float, beta: float, 
                 depth_level: int = 0, action_name: str = "") -> float:
        """遞歸 minimax 算法實現，包含 alpha-beta 剪枝
        
        Args:
            state: 當前遊戲狀態
            depth: 剩餘搜索深度
            is_maximizing: 是否為最大化玩家（我方）
            alpha: alpha 值（最大化玩家的最佳保證值）
            beta: beta 值（最小化玩家的最佳保證值）
            depth_level: 當前搜索深度層級（用於打印縮進）
            action_name: 當前動作名稱
            
        Returns:
            當前狀態的評估值
        """
        self._node_counter += 1
        node_id = self._node_counter
        indent = "    " * depth_level
        
        if self._verbose:
            node_type = "MAX" if is_maximizing else "MIN"
            print(f"{indent}🔍 節點#{node_id} [{node_type}] D{self._max_depth-depth} | α={alpha:.1f} β={beta:.1f}")
            if action_name:
                print(f"{indent}   📋 動作: {action_name}")
        
        # 終局檢查
        if state.is_terminal(self._max_depth) or depth <= 0:
            eval_score = state.evaluate()
            
            if self._verbose:
                terminal_reason = "終局" if state.is_terminal(self._max_depth) else "深度限制"
                print(f"{indent}   🎯 終端評估 ({terminal_reason}): {eval_score:.2f}")
                
                # 顯示評估詳情
                try:
                    our_hp = getattr(state, 'our_hp_ratio', 'N/A')
                    opp_hp = getattr(state, 'opp_hp_ratio', 'N/A')
                    if isinstance(our_hp, float) and isinstance(opp_hp, float):
                        print(f"{indent}      HP: 我方{our_hp:.1%} vs 對手{opp_hp:.1%}")
                except:
                    pass
            
            return eval_score
        
        if is_maximizing:
            # 我方回合 - 最大化
            max_eval = -float("inf")
            
            # 獲取我方可能的行動
            our_actions = self._get_our_possible_actions(state)
            
            if self._verbose:
                print(f"{indent}   💭 我方可選動作: {len(our_actions)} 個")
            
            for i, action_data in enumerate(our_actions):
                move_score, mv, opts = action_data
                child_action_name = self._get_action_name(mv, opts)
                
                if self._verbose:
                    print(f"{indent}   ├── 嘗試動作 {i+1}: {child_action_name}")
                
                new_state = self._apply_our_action(state, move_score, mv, opts)
                eval_score = self._minimax(new_state, depth - 1, False, alpha, beta, depth_level + 1, child_action_name)
                
                if self._verbose:
                    print(f"{indent}   │   ↳ 返回值: {eval_score:.2f}")
                
                if eval_score > max_eval:
                    max_eval = eval_score
                    if self._verbose:
                        print(f"{indent}   │   🌟 新最大值: {max_eval:.2f}")
                
                alpha = max(alpha, eval_score)
                
                # Alpha-beta 剪枝
                if beta <= alpha:
                    if self._verbose:
                        print(f"{indent}   │   ✂️ Alpha-Beta剪枝! (β={beta:.1f} ≤ α={alpha:.1f})")
                        remaining = len(our_actions) - i - 1
                        if remaining > 0:
                            print(f"{indent}   │   🚫 跳過剩餘 {remaining} 個動作")
                    break
            
            if self._verbose:
                print(f"{indent}   📊 MAX節點返回: {max_eval:.2f}")
            return max_eval
        else:
            # 對手回合 - 最小化
            min_eval = float("inf")
            
            # 獲取對手可能的行動
            opp_actions = self._get_opponent_possible_actions(state)
            
            if self._verbose:
                print(f"{indent}   🤖 對手可選動作: {len(opp_actions)} 個")
            
            for i, action_damage in enumerate(opp_actions):
                if self._verbose:
                    print(f"{indent}   ├── 對手動作 {i+1}: 傷害{action_damage:.0f}")
                
                new_state = self._apply_opponent_action(state, action_damage)
                eval_score = self._minimax(new_state, depth - 1, True, alpha, beta, depth_level + 1, f"對手攻擊({action_damage:.0f})")
                
                if self._verbose:
                    print(f"{indent}   │   ↳ 返回值: {eval_score:.2f}")
                
                if eval_score < min_eval:
                    min_eval = eval_score
                    if self._verbose:
                        print(f"{indent}   │   📉 新最小值: {min_eval:.2f}")
                
                beta = min(beta, eval_score)
                
                # Alpha-beta 剪枝
                if beta <= alpha:
                    if self._verbose:
                        print(f"{indent}   │   ✂️ Alpha-Beta剪枝! (β={beta:.1f} ≤ α={alpha:.1f})")
                        remaining = len(opp_actions) - i - 1
                        if remaining > 0:
                            print(f"{indent}   │   🚫 跳過剩餘 {remaining} 個動作")
                    break
            
            if self._verbose:
                print(f"{indent}   📊 MIN節點返回: {min_eval:.2f}")
            return min_eval
    
    def _get_action_name(self, action, opts: Dict[str, bool]) -> str:
        """獲取動作名稱"""
        if opts.get("switch", False):
            return f"換寶可夢→{getattr(action, 'species', getattr(action, 'id', str(action)))}"
        else:
            base_name = getattr(action, 'id', getattr(action, 'species', str(action)))
            if opts.get("terastallize", False):
                return f"{base_name}(太晶化)"
            else:
                return base_name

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
        
        # 1. 添加攻擊招式選項
        available_moves = list(battle.available_moves or [])
        for mv in available_moves:
            # 使用精確傷害計算
            damage_score = self._calculate_precise_damage_score(mv, battle)
            actions.append((damage_score, mv, {"terastallize": False}))
            
            # 如果可以太晶化，也考慮太晶化版本
            if getattr(battle, "can_tera", False):
                tera_type = getattr(our_pokemon, "tera_type", None)
                if tera_type:
                    # TODO: 處理太晶化的精確計算
                    tera_score = damage_score * 1.2  # 簡化處理
                    actions.append((tera_score, mv, {"terastallize": True}))
        
        # 2. 添加換寶可夢選項
        available_switches = list(battle.available_switches or [])
        for switch_pokemon in available_switches:
            switch_score = self._evaluate_switch_value(switch_pokemon, our_pokemon, opp_pokemon, battle)
            actions.append((switch_score, switch_pokemon, {"switch": True}))
        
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
    
    def _calculate_precise_damage_score(self, move, battle) -> float:
        """使用精確傷害計算獲取招式分數"""
        try:
            our_pokemon = battle.active_pokemon
            opp_pokemon = battle.opponent_active_pokemon
            
            if not our_pokemon or not opp_pokemon:
                return 0.0
                
            # 轉換為我們的數據結構
            our_stats, our_types = create_pokemon_from_poke_env(our_pokemon)
            opp_stats, opp_types = create_pokemon_from_poke_env(opp_pokemon)
            
            # 創建招式對象
            precise_move = Move.from_poke_env_move(move)
            
            # 能力變化 (如果有的話)
            our_boosts = dict(getattr(our_pokemon, 'boosts', {}))
            opp_boosts = dict(getattr(opp_pokemon, 'boosts', {}))
            
            # 戰鬥條件
            conditions = BattleConditions(
                weather=str(getattr(battle, 'weather', '')) if getattr(battle, 'weather', None) else None,
                light_screen=any('lightscreen' in str(effect).lower() for effect in getattr(battle, 'side_conditions', {}).get('opponent', [])),
                reflect=any('reflect' in str(effect).lower() for effect in getattr(battle, 'side_conditions', {}).get('opponent', []))
            )
            
            # 計算傷害範圍
            damage_range = self._damage_calculator.calculate_damage(
                precise_move, our_stats, opp_stats, our_types, opp_types,
                our_boosts, opp_boosts, conditions,
                str(getattr(our_pokemon, 'status', '')) if getattr(our_pokemon, 'status', None) else None,
                str(getattr(opp_pokemon, 'status', '')) if getattr(opp_pokemon, 'status', None) else None
            )
            
            # 計算平均傷害並轉換為分數
            avg_damage = self._damage_calculator.get_average_damage(damage_range)
            
            # 根據對手最大HP計算百分比 (估算對手HP為150)
            estimated_opp_hp = opp_stats.hp or 150
            damage_ratio = avg_damage / estimated_opp_hp
            
            # 轉換為與舊系統兼容的分數 (0-500範圍)
            return min(500.0, damage_ratio * 400.0)
            
        except Exception as e:
            # 回退到舊方法
            return estimate_damage_score(move, our_pokemon, opp_pokemon, self._type_helper, False, None)
    
    def _calculate_damage_ratio(self, move, battle, is_our_move: bool) -> float:
        """計算傷害比例"""
        try:
            if is_our_move:
                attacker = battle.active_pokemon
                defender = battle.opponent_active_pokemon
            else:
                attacker = battle.opponent_active_pokemon  
                defender = battle.active_pokemon
                
            if not attacker or not defender:
                return 0.0
                
            # 使用精確傷害計算
            attacker_stats, attacker_types = create_pokemon_from_poke_env(attacker)
            defender_stats, defender_types = create_pokemon_from_poke_env(defender)
            
            from ..utils.damage_calculator import MoveCategory
            precise_move = Move.from_poke_env_move(move) if hasattr(move, 'base_power') else Move('unknown', 80, 'normal', MoveCategory.PHYSICAL)
            
            conditions = BattleConditions()
            damage_range = self._damage_calculator.calculate_damage(
                precise_move, attacker_stats, defender_stats, attacker_types, defender_types,
                {}, {}, conditions
            )
            
            avg_damage = self._damage_calculator.get_average_damage(damage_range)
            estimated_defender_hp = defender_stats.hp or 150
            
            return min(1.0, avg_damage / estimated_defender_hp)
            
        except Exception:
            # 回退到簡化計算
            return min(0.4, 80.0 / 300.0)
    
    def _evaluate_switch_value(self, switch_pokemon, current_pokemon, opponent, battle) -> float:
        """評估換寶可夢的價值
        
        Args:
            switch_pokemon: 要換上的寶可夢
            current_pokemon: 當前寶可夢
            opponent: 對手寶可夢
            battle: 戰鬥對象
            
        Returns:
            換寶可夢的評估分數
        """
        try:
            if not switch_pokemon or not opponent:
                return -50.0  # 負分表示不建議換寶可夢
            
            score = 0.0
            
            # 1. 血量優勢 (30% 權重)
            switch_hp = getattr(switch_pokemon, 'current_hp_fraction', 1.0)
            current_hp = getattr(current_pokemon, 'current_hp_fraction', 1.0)
            hp_advantage = (switch_hp - current_hp) * 100.0
            score += hp_advantage * 0.3
            
            # 2. 類型相剋優勢 (40% 權重) 
            type_advantage = self._calculate_switch_type_advantage(switch_pokemon, opponent)
            score += type_advantage * 0.4
            
            # 3. 抗性評估 - 能否承受對手下一招 (20% 權重)
            survival_score = self._evaluate_switch_survival(switch_pokemon, opponent, battle)
            score += survival_score * 0.2
            
            # 4. 速度優勢 (10% 權重)
            speed_advantage = self._calculate_switch_speed_advantage(switch_pokemon, opponent)
            score += speed_advantage * 0.1
            
            # 5. 換寶可夢的基礎成本 (對手可以自由攻擊)
            switch_penalty = -30.0  # 換寶可夢通常有風險
            score += switch_penalty
            
            # 6. 如果當前寶可夢血量很低，換寶可夢更有價值
            if current_hp < 0.25:
                score += 40.0  # 緊急換寶可夢獎勵
            elif current_hp > 0.8:
                score -= 20.0  # 高血量時不建議換寶可夢
                
            return score
            
        except Exception:
            return -30.0  # 默認略微不建議換寶可夢
    
    def _calculate_switch_type_advantage(self, switch_pokemon, opponent) -> float:
        """計算換寶可夢後的類型優勢"""
        try:
            switch_types = getattr(switch_pokemon, 'types', [])
            opp_types = getattr(opponent, 'types', [])
            
            if not switch_types or not opp_types:
                return 0.0
            
            # 計算我方對對手的攻擊優勢
            our_advantage = 1.0
            for our_type in switch_types:
                for opp_type in opp_types:
                    key = (str(our_type).lower(), str(opp_type).lower())
                    if key in self._damage_calculator.TYPE_CHART:
                        our_advantage *= self._damage_calculator.TYPE_CHART[key]
            
            # 計算對手對我方的攻擊優勢 (抗性)
            opp_advantage = 1.0
            for opp_type in opp_types:
                for our_type in switch_types:
                    key = (str(opp_type).lower(), str(our_type).lower())
                    if key in self._damage_calculator.TYPE_CHART:
                        opp_advantage *= self._damage_calculator.TYPE_CHART[key]
            
            # 綜合評估: 攻擊優勢 - 防禦劣勢
            advantage_score = (our_advantage - 1.0) * 60.0 - (opp_advantage - 1.0) * 40.0
            return max(-100.0, min(100.0, advantage_score))
            
        except Exception:
            return 0.0
    
    def _evaluate_switch_survival(self, switch_pokemon, opponent, battle) -> float:
        """評估換寶可夢後的生存能力"""
        try:
            # 簡化的生存能力評估
            switch_hp = getattr(switch_pokemon, 'current_hp_fraction', 1.0)
            
            # 如果血量很低，生存能力差
            if switch_hp < 0.3:
                return -60.0
            elif switch_hp < 0.5:
                return -20.0
            elif switch_hp > 0.8:
                return 40.0
            else:
                return 10.0
                
        except Exception:
            return 0.0
    
    def _calculate_switch_speed_advantage(self, switch_pokemon, opponent) -> float:
        """計算換寶可夢後的速度優勢"""
        try:
            switch_stats = getattr(switch_pokemon, 'stats', {}) or getattr(switch_pokemon, 'base_stats', {})
            opp_stats = getattr(opponent, 'stats', {}) or getattr(opponent, 'base_stats', {})
            
            switch_speed = switch_stats.get('spe', 85)
            opp_speed = opp_stats.get('spe', 85)
            
            if switch_speed > opp_speed:
                return min(30.0, (switch_speed - opp_speed) / 2.0)
            elif opp_speed > switch_speed:
                return max(-20.0, -(opp_speed - switch_speed) / 3.0)
            else:
                return 0.0
                
        except Exception:
            return 0.0

    def _apply_our_action(self, state: GameState, move_score: float, mv: Any, opts: Dict[str, bool]) -> GameState:
        """應用我方行動後創建新狀態
        
        Args:
            state: 當前狀態
            move_score: 招式傷害分數或換寶可夢分數
            mv: 招式對象或換寶可夢對象
            opts: 選項（如太晶化、換寶可夢）
            
        Returns:
            新的遊戲狀態
        """
        
        # 檢查是否是換寶可夢動作
        if opts.get("switch", False):
            return self._apply_switch_action(state, mv)
        else:
            return self._apply_move_action(state, mv, opts)
    
    def _apply_switch_action(self, state: GameState, switch_pokemon) -> GameState:
        """應用換寶可夢動作"""
        if hasattr(state, 'our_team') and state.our_team:
            new_our_team = copy.deepcopy(state.our_team)
            
            # 找到要換上的寶可夢並將其設為第一個（當前出戰）
            switch_species = str(getattr(switch_pokemon, 'species', switch_pokemon))
            for i, pokemon in enumerate(new_our_team):
                if pokemon.species == switch_species:
                    # 交換位置
                    new_our_team[0], new_our_team[i] = new_our_team[i], new_our_team[0]
                    break
            
            return state.copy_with_changes(
                our_team=new_our_team,
                depth=state.depth + 1
            )
        else:
            # 回退模式：沒有太多變化，只是深度增加
            return GameState(
                state.battle,
                getattr(state, 'our_hp_ratio', 1.0),
                getattr(state, 'opp_hp_ratio', 1.0),
                state.depth + 1,
                llm_provider=state.llm_provider
            )
    
    def _apply_move_action(self, state: GameState, mv: Any, opts: Dict[str, bool]) -> GameState:
        """應用攻擊招式動作"""
        # 使用精確傷害計算
        damage_ratio = self._calculate_damage_ratio(mv, state.battle, True)
        
        # 獨特的 GameState 更新邏輯
        if hasattr(state, 'opp_team') and state.opp_team:
            # 如果有完整隊伍信息，更新當前出戰的寶可夢
            new_opp_team = copy.deepcopy(state.opp_team)
            if new_opp_team:
                current_opp = new_opp_team[0]  # 假設第一個是當前出戰的
                current_opp.hp_ratio = max(0.0, current_opp.hp_ratio - damage_ratio)
            
            return state.copy_with_changes(
                opp_team=new_opp_team,
                depth=state.depth + 1
            )
        else:
            # 回退到簡化模式
            new_opp_hp = max(0.0, getattr(state, 'opp_hp_ratio', 1.0) - damage_ratio)
            return GameState(
                state.battle,
                getattr(state, 'our_hp_ratio', 1.0),
                new_opp_hp,
                state.depth + 1,
                llm_provider=state.llm_provider
            )

    def _apply_opponent_action(self, state: GameState, damage_score: float) -> GameState:
        """應用對手行動後創建新狀態
        
        Args:
            state: 當前狀態
            damage_score: 對手的傷害分數
            
        Returns:
            新的遊戲狀態
        """
        # 簡化的對手傷害計算（由於沒有完整的對手招式信息）
        damage_ratio = min(damage_score / 400.0, 1.0)  # 更保守的估算
        
        # 獨特的 GameState 更新邏輯
        if hasattr(state, 'our_team') and state.our_team:
            new_our_team = copy.deepcopy(state.our_team)
            if new_our_team:
                current_our = new_our_team[0]  # 假設第一個是當前出戰的
                current_our.hp_ratio = max(0.0, current_our.hp_ratio - damage_ratio)
            
            return state.copy_with_changes(
                our_team=new_our_team,
                depth=state.depth + 1
            )
        else:
            # 回退到簡化模式
            new_our_hp = max(0.0, getattr(state, 'our_hp_ratio', 1.0) - damage_ratio)
            return GameState(
                state.battle,
                new_our_hp,
                getattr(state, 'opp_hp_ratio', 1.0),
                state.depth + 1,
                llm_provider=state.llm_provider
            )
