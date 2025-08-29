"""
團隊構建器組件模組

提供多種團隊構建策略，包括隨機選擇、平衡團隊、進攻團隊等。
"""

import random
from typing import List, Optional
from poke_env.teambuilder import Teambuilder


class CustomTeamBuilder(Teambuilder):
    """使用自定義團隊的構建器"""
    
    def __init__(self, team_string: str):
        """初始化自定義團隊構建器
        
        Args:
            team_string: Pokemon Showdown 格式的團隊字符串
        """
        self.team_string = team_string
        self.team = self.join_team(self.parse_showdown_team(team_string))
    
    def yield_team(self):
        """返回自定義團隊"""
        return self.team


class RandomTeamFromPool(Teambuilder):
    """從預設團隊池中隨機選擇團隊"""
    
    def __init__(self, teams: List[str]):
        """初始化團隊池
        
        Args:
            teams: 團隊字符串列表，每個字符串是一個完整的 Pokemon Showdown 團隊
        """
        self.teams = [self.join_team(self.parse_showdown_team(team)) for team in teams]
    
    def yield_team(self):
        """隨機返回一個團隊"""
        return random.choice(self.teams)


def create_teambuilder(team_type: str = "custom", custom_team: Optional[str] = None) -> Teambuilder:
    """創建團隊構建器
    
    Args:
        team_type: 團隊類型 ("custom", "random")
        custom_team: 自定義團隊字符串
    
    Returns:
        配置好的團隊構建器
    """
    if team_type == "custom" and custom_team:
        return CustomTeamBuilder(custom_team)
    
    elif team_type == "random":
        # 使用預設的隨機團隊
        default_teams = [
            """Charizard @ Charizardite-X
Ability: Blaze
EVs: 252 Atk / 4 Def / 252 Spe
Jolly Nature
- Dragon Dance
- Flare Blitz
- Dragon Claw
- Earthquake

Garchomp @ Life Orb
Ability: Rough Skin
EVs: 252 Atk / 4 SpD / 252 Spe
Jolly Nature
- Earthquake
- Dragon Claw
- Stone Edge
- Swords Dance

Rotom-Wash @ Leftovers
Ability: Levitate
EVs: 252 HP / 4 SpA / 252 SpD
Calm Nature
- Volt Switch
- Hydro Pump
- Will-O-Wisp
- Pain Split

Ferrothorn @ Leftovers
Ability: Iron Barbs
EVs: 252 HP / 4 Atk / 252 SpD
Careful Nature
- Spikes
- Leech Seed
- Power Whip
- Protect

Toxapex @ Black Sludge
Ability: Regenerator
EVs: 252 HP / 4 Def / 252 SpD
Calm Nature
- Scald
- Toxic
- Recover
- Haze

Landorus-Therian @ Choice Scarf
Ability: Intimidate
EVs: 252 Atk / 4 Def / 252 Spe
Jolly Nature
- Earthquake
- U-turn
- Stone Edge
- Defog"""
        ]
        return RandomTeamFromPool(default_teams)
    
    else:
        # 默認返回自定義團隊
        return create_teambuilder("custom", custom_team)
