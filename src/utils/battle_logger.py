"""
戰鬥結果記錄工具模組

提供簡單的戰鬥勝負結果記錄功能。
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Optional


class BattleLogger:
    """戰鬥結果記錄器"""
    
    def __init__(self, log_file: str = "battle_results.csv"):
        """初始化戰鬥記錄器
        
        Args:
            log_file: 記錄檔案名稱
        """
        self.log_dir = Path("logs")
        self.log_file = self.log_dir / log_file
        self._ensure_log_dir()
        self._ensure_headers()
    
    def _ensure_log_dir(self) -> None:
        """確保記錄目錄存在"""
        self.log_dir.mkdir(exist_ok=True)
    
    def _ensure_headers(self) -> None:
        """確保 CSV 檔案有標題行"""
        if not self.log_file.exists():
            headers = [
                "timestamp",
                "battle_tag", 
                "result",
                "opponent",
                "our_team",
                "duration_turns",
                "final_score",
                "battle_format"
            ]
            with open(self.log_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
    
    def log_battle_result(
        self,
        battle_tag: str,
        result: str,  # "win" or "loss"
        opponent: Optional[str] = None,
        our_team: Optional[str] = None,
        duration_turns: Optional[int] = None,
        final_score: Optional[str] = None,
        battle_format: Optional[str] = None
    ) -> None:
        """記錄戰鬥結果
        
        Args:
            battle_tag: 戰鬥標識
            result: 戰鬥結果 ("win" 或 "loss")
            opponent: 對手名稱
            our_team: 我們的隊伍資訊
            duration_turns: 戰鬥持續回合數
            final_score: 最終比分
            battle_format: 戰鬥格式
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        row = [
            timestamp,
            battle_tag or "unknown",
            result,
            opponent or "unknown",
            our_team or "",
            duration_turns or "",
            final_score or "",
            battle_format or ""
        ]
        
        with open(self.log_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(row)
    
    def get_recent_results(self, count: int = 10) -> list:
        """獲取最近的戰鬥結果
        
        Args:
            count: 要獲取的結果數量
            
        Returns:
            最近的戰鬥結果列表
        """
        if not self.log_file.exists():
            return []
        
        results = []
        with open(self.log_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            results = list(reader)
        
        return results[-count:] if results else []
    
    def get_win_rate_summary(self) -> dict:
        """獲取勝率統計
        
        Returns:
            包含勝率統計的字典
        """
        if not self.log_file.exists():
            return {"total": 0, "wins": 0, "losses": 0, "win_rate": 0.0}
        
        wins = 0
        losses = 0
        
        with open(self.log_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['result'] == 'win':
                    wins += 1
                elif row['result'] == 'loss':
                    losses += 1
        
        total = wins + losses
        win_rate = (wins / total * 100) if total > 0 else 0.0
        
        return {
            "total": total,
            "wins": wins,
            "losses": losses,
            "win_rate": round(win_rate, 2)
        }


# 全域實例
battle_logger = BattleLogger()