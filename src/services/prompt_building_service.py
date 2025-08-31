"""
提示構建服務模組

提供 LLM 提示構建和解析相關的服務，包括戰鬥提示生成和回應解析。
"""

import json
import re
import requests
from typing import Set, Dict, Any, Optional
from .llm_provider.base import LLMRequest
from ..utils.type_effectiveness_utils import TypeEffectivenessHelper
from .one_step_lookahead_service import build_one_step_lookahead_summary


class LLMPromptBuilder:
    """LLM 提示構建器，負責構建和解析 LLM 提示"""
    
    @staticmethod
    def fetch_move_details(move_id: str) -> Optional[Dict[str, Any]]:
        """從API獲取技能詳細資料
        
        Args:
            move_id: 技能ID
            
        Returns:
            技能詳細資料，如果獲取失敗返回None
        """
        try:
            url = f"https://vibepoking-state-server.zeabur.app/move/{move_id}"

            response = requests.get(url, timeout=3)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            # 如果API調用失敗，靜默處理
            pass
        return None
    
    @staticmethod
    def build_battle_prompt(battle, history_tokens: int = 8) -> LLMRequest:
        """構建戰鬥相關的 LLM 提示
        
        Args:
            battle: 戰鬥對象
            history_tokens: 考慮的歷史回合數
        
        Returns:
            LLM 請求對象
        """
        system_prompt = (
            "You are an expert competitive Pokémon decision-maker. "
            "Analyze the battle situation and respond with a JSON object containing your recommendations. "
            "Format: {\"preferred_moves\": [\"move1\", \"move2\"], \"preferred_switches\": [\"pokemon1\"], "
            "\"strategy\": \"aggressive|defensive|balanced\", \"use_strongest\": true|false, "
            "\"analysis\": \"brief explanation\"}"
        )
        
        # 收集詳細的戰鬥信息
        our_pokemon = battle.active_pokemon
        opp_pokemon = battle.opponent_active_pokemon
        
        our_info = LLMPromptBuilder._format_pokemon_info(our_pokemon, "Our")
        opp_info = LLMPromptBuilder._format_pokemon_info(opp_pokemon, "Opponent")
        
        # 獲取可用技能的詳細資料
        available_moves = []
        moves_details = []
        for move in (battle.available_moves or []):
            move_id = getattr(move, 'id', 'move')
            available_moves.append(move_id)
            
            # 從move對象獲取顯示名稱，然後調用API獲取技能詳細資料
            move_name = getattr(move, 'entry', {}).get('name', move_id)
            move_detail = LLMPromptBuilder.fetch_move_details(move_name)
            if move_detail:
                moves_details.append(
                    f"- {move_detail.get('name', move_name)}: "
                    f"Type: {move_detail.get('type', 'Unknown')}, "
                    f"Power: {move_detail.get('power', 'N/A')}, "
                    f"Accuracy: {move_detail.get('accuracy', 'N/A')}%, "
                    f"PP: {move_detail.get('pp', 'N/A')}, "
                    f"Effect: {move_detail.get('effect_short', move_detail.get('effect', 'No description'))}"
                )
            else:
                moves_details.append(f"- {move_name}: Details not available")
        available_switches = []
        for p in (battle.available_switches or []):
            species = getattr(p, 'species', 'unknown')
            types = ', '.join([str(t) for t in getattr(p, 'types', [])])
            hp = getattr(p, 'current_hp_fraction', 1.0)
            available_switches.append(f"{species} ({types}, HP: {hp:.1%})")
        
        # 近期回合歷史
        history_tokens = max(0, int(history_tokens or 0))
        recent_history = LLMPromptBuilder._format_recent_history(battle, history_tokens)
        
        # 格式化技能詳細資料
        moves_details_text = "\n".join(moves_details) if moves_details else "No detailed move information available"
        
        user_prompt = (
            f"{our_info}\n"
            f"{opp_info}\n"
            f"Can Terastallize: {bool(getattr(battle, 'can_tera', False))}\n"
            f"Available Moves: {available_moves}\n"
            f"Move Details:\n{moves_details_text}\n"
            f"Available Switches: {available_switches}\n"
            f"One-step Lookahead (our action -> approx HPs):\n"
            f"{build_one_step_lookahead_summary(battle, TypeEffectivenessHelper(gen=9))}\n"
            f"Recent History (last {history_tokens} turns):\n{recent_history}\n\n"
            f"Consider type matchups carefully:\n"
            f"- What types is our current Pokémon weak/resistant to?\n"
            f"- What types is the opponent weak/resistant to?\n"
            f"- Should we switch to gain a type advantage?\n"
            f"- Which moves would be most/least effective based on power, accuracy, and effects?\n"
            f"- Consider move effects like paralysis, burn, status conditions that could be strategically important.\n"
        )
        
        return LLMRequest(system_prompt=system_prompt, user_prompt=user_prompt)

    @staticmethod
    def _format_pokemon_info(pokemon, label: str) -> str:
        """格式化寶可夢信息
        
        Args:
            pokemon: 寶可夢對象
            label: 標籤 (例如 "Our" 或 "Opponent")
        
        Returns:
            格式化的寶可夢信息字符串
        """
        if pokemon is None:
            return f"{label} Pokémon: Unknown"
        
        species = getattr(pokemon, 'species', 'Unknown')
        types = getattr(pokemon, 'types', [])
        type_str = ', '.join([str(t) for t in types]) if types else 'Unknown'
        hp_fraction = getattr(pokemon, 'current_hp_fraction', 1.0)
        
        # 獲取狀態異常信息
        status = getattr(pokemon, 'status', None)
        status_info = f", Status: {status}" if status else ""
        
        return f"{label} Pokémon: {species} ({type_str}, HP: {hp_fraction:.1%}{status_info})"

    @staticmethod
    def parse_llm_response(llm_output: str) -> tuple[Set[str], Set[str], bool]:
        """解析 LLM 回應，提取偏好信息
        
        Args:
            llm_output: LLM 的原始輸出
            
        Returns:
            (偏好招式 ID 集合, 偏好切換寶可夢集合, 是否偏好最強招式)
        """
        # 首先嘗試 JSON 解析
        try:
            # 尋找 JSON 物件（可能被包裹在其他文字中）
            json_match = re.search(r'\{.*\}', llm_output, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                data = json.loads(json_str)
                
                # 提取偏好招式
                llm_pref_ids = set()
                if 'preferred_moves' in data and isinstance(data['preferred_moves'], list):
                    for move in data['preferred_moves']:
                        if isinstance(move, str):
                            # 正規化招式名稱
                            move_normalized = move.lower().replace('-', '').replace(' ', '')
                            llm_pref_ids.add(move_normalized)
                
                # 提取偏好切換寶可夢
                llm_switch_prefs = set()
                if 'preferred_switches' in data and isinstance(data['preferred_switches'], list):
                    for pokemon in data['preferred_switches']:
                        if isinstance(pokemon, str):
                            # 正規化寶可夢名稱
                            pokemon_normalized = pokemon.lower().replace('-', '').replace(' ', '')
                            llm_switch_prefs.add(pokemon_normalized)
                
                # 提取是否使用最強招式
                prefers_strongest = data.get('use_strongest', False)
                
                return llm_pref_ids, llm_switch_prefs, prefers_strongest
                
        except (json.JSONDecodeError, AttributeError, KeyError):
            pass
        
        # 回退到舊的關鍵詞解析方法
        llm_output_lower = llm_output.lower()
        
        # 提取招式偏好
        llm_pref_ids = set()
        if "terablast" in llm_output_lower:
            llm_pref_ids.add("terablast")
        if "u-turn" in llm_output_lower or "uturn" in llm_output_lower:
            llm_pref_ids.add("uturn")
        if "thunderbolt" in llm_output_lower:
            llm_pref_ids.add("thunderbolt")
        if "ice beam" in llm_output_lower or "icebeam" in llm_output_lower:
            llm_pref_ids.add("icebeam")
        if "flamethrower" in llm_output_lower:
            llm_pref_ids.add("flamethrower")
        if "earthquake" in llm_output_lower:
            llm_pref_ids.add("earthquake")
        if "close combat" in llm_output_lower or "closecombat" in llm_output_lower:
            llm_pref_ids.add("closecombat")
        
        # 提取切換偏好（尋找常見寶可夢名稱）
        llm_switch_prefs = set()
        common_pokemon = [
            "pikachu", "charizard", "blastoise", "venusaur", "garchomp", 
            "dragonite", "tyranitar", "metagross", "salamence", "lucario"
        ]
        for pokemon in common_pokemon:
            if pokemon in llm_output_lower:
                llm_switch_prefs.add(pokemon)
        
        # 尋找 "switch to" 模式
        switch_pattern = r"switch\s+to\s+(\w+)"
        switch_matches = re.findall(switch_pattern, llm_output_lower)
        for match in switch_matches:
            llm_switch_prefs.add(match.lower())
            
        prefers_strongest = "strongest" in llm_output_lower or "powerful" in llm_output_lower
        
        return llm_pref_ids, llm_switch_prefs, prefers_strongest

    @staticmethod
    def _format_recent_history(battle, max_turns: int) -> str:
        """格式化最近的戰鬥歷史
        
        嘗試從 battle._turn_logs（如果存在）讀取最近 N 回合的記錄，
        並以簡潔的多行文字展示。結構未知時回退為 str(entry)。
        """
        try:
            logs = list(getattr(battle, "_turn_logs", []) or [])
        except Exception:
            logs = []
        if not logs or max_turns <= 0:
            return "(no recent history)"
        # 取最後 max_turns 條
        recent = logs[-max_turns:]
        start_index = len(logs) - len(recent) + 1
        lines = []
        for i, entry in enumerate(recent, start=start_index):
            try:
                if isinstance(entry, dict):
                    turn = entry.get("turn", i)
                    our = entry.get("our_action") or entry.get("our") or entry.get("us")
                    opp = entry.get("opp_action") or entry.get("opponent") or entry.get("opp")
                    outcome = entry.get("outcome") or entry.get("result")
                    parts = [f"Turn {turn}:"]
                    if our is not None:
                        parts.append(f"our={our}")
                    if opp is not None:
                        parts.append(f"opp={opp}")
                    if outcome is not None:
                        parts.append(f"outcome={outcome}")
                    line = " ".join(parts)
                elif isinstance(entry, (list, tuple)) and len(entry) >= 2:
                    line = f"Turn {i}: our={entry[0]}, opp={entry[1]}"
                else:
                    line = f"Turn {i}: {str(entry)}"
            except Exception:
                line = f"Turn {i}: {str(entry)}"
            lines.append(line)
        return "\n".join(lines)
