"""
團隊構建組件模組

提供寶可夢隊伍構建相關的組件，包括隨機隊伍選擇器。
"""

import numpy as np
from poke_env.teambuilder import Teambuilder


class RandomTeamFromPool(Teambuilder):
    """從預定義隊伍池中隨機選擇隊伍的團隊構建器"""
    
    def __init__(self, teams):
        """初始化隊伍池
        
        Args:
            teams: 隊伍字符串列表
        """
        self.teams = [self.join_team(self.parse_showdown_team(team)) for team in teams]

    def yield_team(self):
        """隨機選擇並返回一個隊伍
        
        Returns:
            隨機選擇的隊伍
        """
        return np.random.choice(self.teams)
