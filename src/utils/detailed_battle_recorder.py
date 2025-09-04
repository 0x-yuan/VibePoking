"""
Detailed Battle Recorder Module

Provides comprehensive battle process recording, including turn-by-turn decision processes, 
LLM interactions, Minimax analysis, and complete battle state tracking.
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from poke_env.battle import Battle


@dataclass
class LLMInteraction:
    """LLM 交互記錄"""
    system_prompt: str
    user_prompt: str
    response: str
    parsed_preferences: Dict[str, Any]
    generation_time: float


@dataclass
class MinimaxAnalysis:
    """Minimax 分析記錄"""
    search_depth: int
    nodes_evaluated: int
    candidates: List[Dict[str, Any]]
    best_action: Dict[str, Any]
    search_time: float
    evaluation_details: Optional[Dict[str, Any]] = None


@dataclass
class TurnRecord:
    """回合記錄"""
    turn_number: int
    timestamp: str
    battle_state: Dict[str, Any]
    llm_interaction: Optional[LLMInteraction]
    minimax_analysis: Optional[MinimaxAnalysis]
    selected_action: Dict[str, Any]
    opponent_action: Optional[Dict[str, Any]]
    turn_outcome: Dict[str, Any]
    decision_time: float


@dataclass
class BattleMetadata:
    """戰鬥元數據"""
    battle_id: str
    start_timestamp: str
    end_timestamp: Optional[str]
    result: Optional[str]  # "win" or "loss"
    opponent: str
    battle_format: str
    duration_turns: int
    final_score: Optional[str]


@dataclass
class TeamConfiguration:
    """隊伍配置"""
    our_team: List[Dict[str, Any]]
    opponent_team: List[Dict[str, Any]]


@dataclass
class PerformanceMetrics:
    """性能指標"""
    total_decision_time: float
    avg_decision_time: float
    llm_calls: int
    minimax_evaluations: int
    search_efficiency: float


class DetailedBattleRecorder:
    """詳細戰鬥記錄器"""
    
    def __init__(self, records_dir: str = "records"):
        """Initialize detailed battle recorder
        
        Args:
            records_dir: Records directory name
        """
        self.records_dir = Path(records_dir)
        self.records_dir.mkdir(exist_ok=True)
        
        # Current battle recording data
        self.current_battle: Optional[str] = None
        self.battle_data: Dict[str, Any] = {}
        self.turn_records: List[TurnRecord] = []
        self.performance_metrics = {
            "total_decision_time": 0.0,
            "llm_calls": 0,
            "minimax_evaluations": 0
        }
    
    def start_battle_recording(self, battle: Battle) -> None:
        """Start recording a battle
        
        Args:
            battle: Battle object
        """
        battle_id = getattr(battle, 'battle_tag', f"battle_{int(time.time())}")
        self.current_battle = battle_id
        
        # Initialize battle metadata
        self.battle_data = {
            "metadata": BattleMetadata(
                battle_id=battle_id,
                start_timestamp=datetime.now().isoformat(),
                end_timestamp=None,
                result=None,
                opponent=getattr(battle, 'opponent_username', 'unknown'),
                battle_format=getattr(battle, 'format', 'unknown'),
                duration_turns=0,
                final_score=None
            ),
            "team_configuration": self._extract_team_configs(battle),
            "turns": [],
            "performance_metrics": None
        }
        
        self.turn_records = []
        self.performance_metrics = {
            "total_decision_time": 0.0,
            "llm_calls": 0,
            "minimax_evaluations": 0
        }
    
    def record_turn_start(self, battle: Battle, turn_number: int) -> str:
        """Record turn start state
        
        Args:
            battle: Battle object
            turn_number: Turn number
            
        Returns:
            Turn record ID
        """
        turn_id = f"{self.current_battle}_turn_{turn_number}"
        
        battle_state = self._extract_battle_state(battle)
        
        turn_record = TurnRecord(
            turn_number=turn_number,
            timestamp=datetime.now().isoformat(),
            battle_state=battle_state,
            llm_interaction=None,
            minimax_analysis=None,
            selected_action={},
            opponent_action=None,
            turn_outcome={},
            decision_time=0.0
        )
        
        self.turn_records.append(turn_record)
        return turn_id
    
    def record_llm_interaction(
        self,
        turn_index: int,
        system_prompt: str,
        user_prompt: str,
        response: str,
        parsed_preferences: Dict[str, Any],
        generation_time: float
    ) -> None:
        """Record LLM interaction process
        
        Args:
            turn_index: Turn index
            system_prompt: System prompt
            user_prompt: User prompt
            response: LLM response
            parsed_preferences: Parsed preferences
            generation_time: Generation time
        """
        if turn_index < len(self.turn_records):
            self.turn_records[turn_index].llm_interaction = LLMInteraction(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response=response,
                parsed_preferences=parsed_preferences,
                generation_time=generation_time
            )
            self.performance_metrics["llm_calls"] += 1
    
    def record_minimax_analysis(
        self,
        turn_index: int,
        search_depth: int,
        nodes_evaluated: int,
        candidates: List[Dict[str, Any]],
        best_action: Dict[str, Any],
        search_time: float,
        evaluation_details: Optional[Dict[str, Any]] = None
    ) -> None:
        """記錄 Minimax 分析過程
        
        Args:
            turn_index: 回合索引
            search_depth: 搜索深度
            nodes_evaluated: 評估節點數
            candidates: 候選動作列表
            best_action: 最佳動作
            search_time: 搜索時間
            evaluation_details: 評估詳情
        """
        if turn_index < len(self.turn_records):
            self.turn_records[turn_index].minimax_analysis = MinimaxAnalysis(
                search_depth=search_depth,
                nodes_evaluated=nodes_evaluated,
                candidates=candidates,
                best_action=best_action,
                search_time=search_time,
                evaluation_details=evaluation_details
            )
            self.performance_metrics["minimax_evaluations"] += 1
    
    def record_selected_action(
        self,
        turn_index: int,
        action: Dict[str, Any],
        decision_time: float
    ) -> None:
        """記錄選定的動作
        
        Args:
            turn_index: 回合索引
            action: 選定的動作
            decision_time: 決策時間
        """
        if turn_index < len(self.turn_records):
            self.turn_records[turn_index].selected_action = action
            self.turn_records[turn_index].decision_time = decision_time
            self.performance_metrics["total_decision_time"] += decision_time
    
    def record_turn_outcome(
        self,
        turn_index: int,
        opponent_action: Optional[Dict[str, Any]],
        turn_outcome: Dict[str, Any]
    ) -> None:
        """記錄回合結果
        
        Args:
            turn_index: 回合索引
            opponent_action: 對手動作
            turn_outcome: 回合結果
        """
        if turn_index < len(self.turn_records):
            self.turn_records[turn_index].opponent_action = opponent_action
            self.turn_records[turn_index].turn_outcome = turn_outcome
    
    def finish_battle_recording(self, battle: Battle, result: str, final_score: str) -> str:
        """完成戰鬥記錄並保存文件
        
        Args:
            battle: 戰鬥對象
            result: 戰鬥結果
            final_score: 最終比分
            
        Returns:
            保存的文件路徑
        """
        if not self.current_battle:
            return ""
        
        # 更新戰鬥元數據
        metadata = self.battle_data["metadata"]
        metadata.end_timestamp = datetime.now().isoformat()
        metadata.result = result
        metadata.final_score = final_score
        metadata.duration_turns = getattr(battle, 'turn', len(self.turn_records))
        
        # 計算性能指標
        avg_decision_time = (
            self.performance_metrics["total_decision_time"] / max(len(self.turn_records), 1)
        )
        search_efficiency = (
            self.performance_metrics["minimax_evaluations"] / max(self.performance_metrics["llm_calls"], 1)
        )
        
        performance_metrics = PerformanceMetrics(
            total_decision_time=self.performance_metrics["total_decision_time"],
            avg_decision_time=avg_decision_time,
            llm_calls=self.performance_metrics["llm_calls"],
            minimax_evaluations=self.performance_metrics["minimax_evaluations"],
            search_efficiency=search_efficiency
        )
        
        # 構建最終記錄
        complete_record = {
            "metadata": asdict(metadata),
            "team_configuration": self.battle_data["team_configuration"],
            "turns": [asdict(turn) for turn in self.turn_records],
            "performance_metrics": asdict(performance_metrics)
        }
        
        # 保存到文件
        filename = f"{self.current_battle}.json"
        filepath = self.records_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(complete_record, f, indent=2, ensure_ascii=False)
        
        # 清理當前記錄
        self.current_battle = None
        self.battle_data = {}
        self.turn_records = []
        
        return str(filepath)
    
    def _extract_team_configs(self, battle: Battle) -> Dict[str, Any]:
        """提取隊伍配置
        
        Args:
            battle: 戰鬥對象
            
        Returns:
            隊伍配置字典
        """
        try:
            our_team = []
            for pokemon in battle.team.values():
                pokemon_data = {
                    "species": getattr(pokemon, 'species', 'unknown'),
                    "level": getattr(pokemon, 'level', 50),
                    "types": [str(t) for t in getattr(pokemon, 'types', [])],
                    "stats": dict(getattr(pokemon, 'stats', {}) or {}),
                    "moves": [str(move) for move in getattr(pokemon, 'moves', {}).keys()],
                    "ability": str(getattr(pokemon, 'ability', 'unknown')),
                    "item": str(getattr(pokemon, 'item', None) or 'none')
                }
                our_team.append(pokemon_data)
            
            opponent_team = []
            for pokemon in battle.opponent_team.values():
                pokemon_data = {
                    "species": getattr(pokemon, 'species', 'unknown'),
                    "level": getattr(pokemon, 'level', 50),
                    "types": [str(t) for t in getattr(pokemon, 'types', [])],
                    "stats": dict(getattr(pokemon, 'stats', {}) or {}),
                    "moves": [str(move) for move in getattr(pokemon, 'moves', {}).keys()],
                    "ability": str(getattr(pokemon, 'ability', 'unknown')),
                    "item": str(getattr(pokemon, 'item', None) or 'none')
                }
                opponent_team.append(pokemon_data)
            
            return {
                "our_team": our_team,
                "opponent_team": opponent_team
            }
        except Exception:
            return {"our_team": [], "opponent_team": []}
    
    def _extract_battle_state(self, battle: Battle) -> Dict[str, Any]:
        """提取當前戰鬥狀態
        
        Args:
            battle: 戰鬥對象
            
        Returns:
            戰鬥狀態字典
        """
        try:
            our_pokemon = battle.active_pokemon
            opp_pokemon = battle.opponent_active_pokemon
            
            our_data = None
            if our_pokemon:
                our_data = {
                    "species": getattr(our_pokemon, 'species', 'unknown'),
                    "hp_fraction": getattr(our_pokemon, 'current_hp_fraction', 0.0),
                    "status": str(getattr(our_pokemon, 'status', None) or 'none'),
                    "types": [str(t) for t in getattr(our_pokemon, 'types', [])],
                    "stats": dict(getattr(our_pokemon, 'stats', {}) or {}),
                    "boosts": dict(getattr(our_pokemon, 'boosts', {}) or {}),
                    "moves": [str(move.id) for move in getattr(battle, 'available_moves', [])],
                    "available_switches": [str(p.species) for p in getattr(battle, 'available_switches', [])]
                }
            
            opp_data = None
            if opp_pokemon:
                opp_data = {
                    "species": getattr(opp_pokemon, 'species', 'unknown'),
                    "hp_fraction": getattr(opp_pokemon, 'current_hp_fraction', 0.0),
                    "status": str(getattr(opp_pokemon, 'status', None) or 'none'),
                    "types": [str(t) for t in getattr(opp_pokemon, 'types', [])],
                    "stats": dict(getattr(opp_pokemon, 'stats', {}) or {}),
                    "boosts": dict(getattr(opp_pokemon, 'boosts', {}) or {})
                }
            
            return {
                "turn": getattr(battle, 'turn', 0),
                "can_terastallize": bool(getattr(battle, 'can_tera', False)),
                "weather": str(getattr(battle, 'weather', None) or 'none'),
                "field_effects": [str(effect) for effect in getattr(battle, 'fields', [])],
                "side_conditions": {
                    "our": [str(condition) for condition in getattr(battle, 'side_conditions', {}).get('player', [])],
                    "opponent": [str(condition) for condition in getattr(battle, 'side_conditions', {}).get('opponent', [])]
                },
                "our_pokemon": our_data,
                "opponent_pokemon": opp_data,
                "team_status": {
                    "our_alive": len([p for p in battle.team.values() if not p.fainted]),
                    "opp_alive": len([p for p in battle.opponent_team.values() if not p.fainted])
                }
            }
        except Exception:
            return {
                "turn": getattr(battle, 'turn', 0),
                "error": "Failed to extract battle state"
            }
    
    def get_current_turn_index(self) -> int:
        """獲取當前回合索引"""
        return len(self.turn_records) - 1 if self.turn_records else -1
    
    def is_recording(self) -> bool:
        """檢查是否正在記錄"""
        return self.current_battle is not None


# 全域實例
detailed_recorder = DetailedBattleRecorder()