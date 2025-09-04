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
from ..utils.detailed_battle_recorder import detailed_recorder
from poke_env.battle import Battle
import time
from datetime import datetime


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
        """Execute main decision logic with detailed recording"""
        # Prepare turn history container
        if not hasattr(battle, "_turn_logs"):
            battle._turn_logs = []
        
        # Start detailed recording if not already started
        if not detailed_recorder.is_recording():
            detailed_recorder.start_battle_recording(battle)
        
        # Record turn start
        turn_number = getattr(battle, 'turn', len(battle._turn_logs) + 1)
        turn_start_time = time.time()
        detailed_recorder.record_turn_start(battle, turn_number)
        current_turn_index = detailed_recorder.get_current_turn_index()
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
        
        # 2) Get LLM response with detailed recording
        llm_start_time = time.time()
        try:
            llm_output = self._llm.generate(llm_request).lower()
            console_manager.print_llm_response(llm_output)
            llm_generation_time = time.time() - llm_start_time
            
            # 3) Parse LLM preferences
            llm_pref_ids, llm_switch_prefs, prefers_strongest = self._prompt_builder.parse_llm_response(llm_output)
            
            # Record LLM interaction
            detailed_recorder.record_llm_interaction(
                turn_index=current_turn_index,
                system_prompt=llm_request.system_prompt,
                user_prompt=llm_request.user_prompt,
                response=llm_output,
                parsed_preferences={
                    "preferred_moves": list(llm_pref_ids),
                    "preferred_switches": list(llm_switch_prefs),
                    "prefers_strongest": prefers_strongest
                },
                generation_time=llm_generation_time
            )
            
        except Exception as e:
            console_manager.print_error(f"LLM error: {e}, using fallback strategy")
            return self._fallback_decision(battle)

        # 4) Candidate action sampling
        consider_tera = bool(getattr(battle, "can_tera", False))
        action_candidates = self._move_analyzer.analyze_moves(
            battle, llm_pref_ids, llm_switch_prefs, prefers_strongest, consider_tera
        )

        # If no attack moves, use fallback strategy
        if not action_candidates:
            console_manager.print_info("No action candidates found, using fallback")
            return self._fallback_decision(battle)

        # 5) Use minimax to select best action with detailed recording
        minimax_start_time = time.time()
        
        # Prepare candidates for recording
        candidates_for_recording = []
        for score, action, opts in action_candidates:
            candidate_data = {
                "score": score,
                "action_type": "move" if not opts.get("is_switch", False) else "switch",
                "action_id": getattr(action, 'id', getattr(action, 'species', str(action))),
                "options": opts
            }
            candidates_for_recording.append(candidate_data)
        
        best_action = self._minimax_engine.select_best_action(action_candidates, battle)
        minimax_time = time.time() - minimax_start_time
        
        # Record minimax analysis
        if best_action:
            action, opts = best_action
            best_action_data = {
                "action_type": "move" if not opts.get("is_switch", False) else "switch",
                "action_id": getattr(action, 'id', getattr(action, 'species', str(action))),
                "options": opts
            }
        else:
            best_action_data = {"error": "no_best_action_found"}
        
        detailed_recorder.record_minimax_analysis(
            turn_index=current_turn_index,
            search_depth=getattr(self._minimax_engine, '_max_depth', 3),
            nodes_evaluated=getattr(self._minimax_engine, '_node_counter', 0),
            candidates=candidates_for_recording,
            best_action=best_action_data,
            search_time=minimax_time
        )

        # 6) Build and record final decision
        total_decision_time = time.time() - turn_start_time
        
        if best_action is not None:
            action, opts = best_action
            
            # Record selected action
            selected_action_data = {
                "action_type": "move" if not opts.get("is_switch", False) else "switch",
                "action_id": getattr(action, 'id', getattr(action, 'species', str(action))),
                "options": opts,
                "execution_time": datetime.now().isoformat()
            }
            
            detailed_recorder.record_selected_action(
                turn_index=current_turn_index,
                action=selected_action_data,
                decision_time=total_decision_time
            )
            
            # Check if it's a switch action
            if opts.get("is_switch", False):
                # Switch Pokemon
                console_manager.print_info(f"Switching to: {getattr(action, 'species', 'unknown')}")
                # Record turn history
                self._log_turn(
                    battle,
                    our_action=f"switch:{getattr(action, 'species', 'unknown')}",
                    is_switch=True,
                    terastallize=False,
                )
                return self.create_order(action)
            else:
                # Use move
                console_manager.print_info(f"Selected move: {getattr(action, 'id', 'unknown')}")
                if opts.get("terastallize", False):
                    console_manager.print_info("Using Terastallization")
                
                # Record turn history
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
        """Battle finished callback with detailed recording"""
        try:
            # Determine battle result
            result = "win" if battle.won else "loss"
            
            # Collect battle information
            battle_tag = getattr(battle, 'battle_tag', f"battle_{battle.turn}")
            opponent = getattr(battle, 'opponent_username', 'unknown')
            duration_turns = getattr(battle, 'turn', 0)
            battle_format = getattr(battle, 'format', 'unknown')
            
            # Calculate final score (surviving Pokemon count)
            our_alive = len([p for p in battle.team.values() if not p.fainted])
            opp_alive = len([p for p in battle.opponent_team.values() if not p.fainted])
            final_score = f"{our_alive}-{opp_alive}"
            
            # Collect team information
            our_team = ", ".join([p.species for p in battle.team.values()])
            
            # Finish detailed recording and save complete battle record
            if detailed_recorder.is_recording():
                detailed_file_path = detailed_recorder.finish_battle_recording(battle, result, final_score)
                console_manager.print_info(f"Detailed battle record saved: {detailed_file_path}")
            
            # Record battle result in summary log
            battle_logger.log_battle_result(
                battle_tag=battle_tag,
                result=result,
                opponent=opponent,
                our_team=our_team,
                duration_turns=duration_turns,
                final_score=final_score,
                battle_format=battle_format
            )
            
            # Display concise battle result in console
            console_manager.print_success(f"Battle finished: {result.upper()} vs {opponent} ({final_score})")
            
        except Exception as e:
            console_manager.print_error(f"Error recording battle result: {e}")
