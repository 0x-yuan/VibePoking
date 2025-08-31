"""
寶可夢冠軍玩家組件模組

整合所有服務的主要玩家類，使用 LLM 和 Minimax 算法進行決策。
"""

from typing import Optional
from poke_env.player import Player
from ..services.llm_provider.base import LLMProvider, StubLLMProvider
from ..utils.type_effectiveness_utils import TypeEffectivenessHelper
from ..services.move_analysis_service import MoveAnalyzer
from ..services.prompt_building_service import LLMPromptBuilder
from ..services.minimax_engine_service import MinimaxEngine
from ..utils.console_manager import console_manager
from ..utils.battle_logger import battle_logger
from poke_env.battle import Battle


class PokeChampLLMMinimaxPlayer(Player):
    """使用 LLM 和 Minimax 的寶可夢冠軍玩家"""
    
    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        gen: int = 9,
        max_action_candidates: int = 3,
        log_level: int = 25,
        **kwargs,
    ):
        """初始化玩家
        
        Args:
            llm_provider: LLM 提供者，如果為 None 則使用預設
            gen: 寶可夢世代
            max_action_candidates: 最大動作候選數量
            log_level: 日誌級別
            **kwargs: 其他參數
        """
        super().__init__(log_level=log_level, **kwargs)
        
        self._llm = llm_provider or StubLLMProvider()
        
        # 初始化輔助類
        self._type_helper = TypeEffectivenessHelper(gen=gen)
        self._move_analyzer = MoveAnalyzer(self._type_helper, max_action_candidates)
        self._prompt_builder = LLMPromptBuilder()
        self._minimax_engine = MinimaxEngine(self._type_helper, llm_provider=self._llm)

    def choose_move(self, battle: Battle):
        """選擇移動的核心決策方法"""
        try:
            # 0) 邊緣情況的回退
            if battle is None or (not battle.available_moves and not battle.available_switches):
                return self.choose_random_move(battle)
            
            return self._make_decision(battle)
        except Exception as e:
            console_manager.print_error(f"Critical error in choose_move: {e}")
            import traceback
            traceback.print_exc()
            return self._fallback_decision(battle)

    def _make_decision(self, battle: Battle):
        """執行主要決策邏輯"""
        # 準備回合歷史容器
        if not hasattr(battle, "_turn_logs"):
            battle._turn_logs = []
        # 1) 構建結構化提示
        history_tokens = max(0, min(8, len(getattr(battle, "_turn_logs", []))))
        llm_request = self._prompt_builder.build_battle_prompt(battle, history_tokens)
        
        # 使用 Rich 控制台輸出戰鬥提示
        battle_data = {
            'battle_tag': getattr(battle, 'battle_tag', 'unknown'),
            'our_pokemon': getattr(battle.active_pokemon, 'species', 'unknown'),
            'opponent_pokemon': getattr(battle.opponent_active_pokemon, 'species', 'unknown'),
            'can_tera': bool(getattr(battle, 'can_tera', False)),
            'available_moves': [getattr(m, 'id', 'move') for m in (battle.available_moves or [])],
            'available_switches': [getattr(p, 'species', 'mon') for p in (battle.available_switches or [])]
        }
        console_manager.print_battle_info(battle_data)
        
        # 輸出 LLM 提示內容
        console_manager.print_info("=== LLM Prompt ===")
        console_manager.print_info(f"System: {llm_request.system_prompt}")
        console_manager.print_info(f"User: {llm_request.user_prompt}")
        
        # 2) 獲取 LLM 回應 (加入錯誤處理)
        try:
            llm_output = self._llm.generate(llm_request).lower()
            console_manager.print_llm_response(llm_output)
        except Exception as e:
            console_manager.print_error(f"LLM error: {e}, using fallback strategy")
            return self._fallback_decision(battle)
        
        # 3) 解析 LLM 偏好
        llm_pref_ids, llm_switch_prefs, prefers_strongest = self._prompt_builder.parse_llm_response(llm_output)

        # 4) 候選動作採樣
        consider_tera = bool(getattr(battle, "can_tera", False))
        action_candidates = self._move_analyzer.analyze_moves(
            battle, llm_pref_ids, llm_switch_prefs, prefers_strongest, consider_tera
        )

        # 如果沒有攻擊招式，使用後備策略
        if not action_candidates:
            console_manager.print_info("No action candidates found, using fallback")
            return self._fallback_decision(battle)

        # 5) 使用 minimax 選擇最佳動作
        best_action = self._minimax_engine.select_best_action(action_candidates, battle)

        # 6) 構建指令
        if best_action is not None:
            action, opts = best_action
            
            # 檢查是否為切換動作
            if opts.get("is_switch", False):
                # 切換寶可夢
                console_manager.print_info(f"Switching to: {getattr(action, 'species', 'unknown')}")
                # 記錄回合歷史
                self._log_turn(
                    battle,
                    our_action=f"switch:{getattr(action, 'species', 'unknown')}",
                    is_switch=True,
                    terastallize=False,
                )
                return self.create_order(action)
            else:
                # 使用招式
                console_manager.print_info(f"Selected move: {getattr(action, 'id', 'unknown')}")
                if opts.get("terastallize", False):
                    console_manager.print_info("Using Terastallization")
                
                # 記錄回合歷史
                self._log_turn(
                    battle,
                    our_action=f"move:{getattr(action, 'id', 'unknown')}",
                    is_switch=False,
                    terastallize=bool(opts.get("terastallize", False) and consider_tera),
                )
                if opts.get("terastallize", False) and consider_tera:
                    return self.create_order(action, terastallize=True)
                return self.create_order(action)

        # 最後的後備方案
        console_manager.print_info("No best action found, using fallback")
        return self._fallback_decision(battle)

    def _fallback_decision(self, battle: Battle):
        """當 LLM 失敗時的後備決策方法"""
        console_manager.print_info("Using fallback decision strategy")
        
        # 簡單的後備策略：優先考慮切換如果當前寶可夢血量很低
        if hasattr(battle.active_pokemon, 'current_hp_fraction'):
            if battle.active_pokemon.current_hp_fraction < 0.2 and battle.available_switches:
                # 切換到血量最高的寶可夢
                best_switch = max(
                    battle.available_switches,
                    key=lambda p: getattr(p, 'current_hp_fraction', 0)
                )
                console_manager.print_info(f"Fallback: Switching to {getattr(best_switch, 'species', 'unknown')}")
                # 記錄回合歷史
                if not hasattr(battle, "_turn_logs"):
                    battle._turn_logs = []
                self._log_turn(
                    battle,
                    our_action=f"switch:{getattr(best_switch, 'species', 'unknown')}",
                    is_switch=True,
                    terastallize=False,
                )
                return self.create_order(best_switch)
        
        # 否則選擇威力最高的招式
        if battle.available_moves:
            from ..utils.type_effectiveness_utils import safe_base_power
            best_move = max(
                battle.available_moves,
                key=lambda m: safe_base_power(m)
            )
            console_manager.print_info(f"Fallback: Using strongest move {getattr(best_move, 'id', 'unknown')}")
            # 記錄回合歷史
            if not hasattr(battle, "_turn_logs"):
                battle._turn_logs = []
            self._log_turn(
                battle,
                our_action=f"move:{getattr(best_move, 'id', 'unknown')}",
                is_switch=False,
                terastallize=False,
            )
            return self.create_order(best_move)
        
        # 最後的後備方案
        return self.choose_random_move(battle)

    def _log_turn(self, battle: Battle, our_action: str, is_switch: bool, terastallize: bool) -> None:
        """記錄簡易回合歷史到 battle._turn_logs"""
        try:
            if not hasattr(battle, "_turn_logs"):
                battle._turn_logs = []
            turn_index = getattr(battle, "turn", len(battle._turn_logs) + 1)
            entry = {
                "turn": turn_index,
                "our_action": our_action,
                "is_switch": bool(is_switch),
                "terastallize": bool(terastallize),
                "our": getattr(battle.active_pokemon, 'species', 'unknown'),
                "opp": getattr(battle.opponent_active_pokemon, 'species', 'unknown'),
            }
            battle._turn_logs.append(entry)
        except Exception:
            # 忽略記錄錯誤以避免干擾對戰流程
            pass

    def _battle_finished_callback(self, battle: Battle) -> None:
        """戰鬥結束時的回調函數"""
        try:
            # 確定戰鬥結果
            result = "win" if battle.won else "loss"
            
            # 收集戰鬥資訊
            battle_tag = getattr(battle, 'battle_tag', f"battle_{battle.turn}")
            opponent = getattr(battle, 'opponent_username', 'unknown')
            duration_turns = getattr(battle, 'turn', 0)
            battle_format = getattr(battle, 'format', 'unknown')
            
            # 計算最終比分 (存活的寶可夢數量)
            our_alive = len([p for p in battle.team.values() if not p.fainted])
            opp_alive = len([p for p in battle.opponent_team.values() if not p.fainted])
            final_score = f"{our_alive}-{opp_alive}"
            
            # 收集隊伍資訊
            our_team = ", ".join([p.species for p in battle.team.values()])
            
            # 記錄戰鬥結果
            battle_logger.log_battle_result(
                battle_tag=battle_tag,
                result=result,
                opponent=opponent,
                our_team=our_team,
                duration_turns=duration_turns,
                final_score=final_score,
                battle_format=battle_format
            )
            
            # 在控制台顯示簡潔的戰鬥結果
            console_manager.print_success(f"戰鬥結束: {result.upper()} vs {opponent} ({final_score})")
            
        except Exception as e:
            console_manager.print_error(f"記錄戰鬥結果時發生錯誤: {e}")
