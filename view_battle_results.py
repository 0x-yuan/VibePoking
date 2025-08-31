#!/usr/bin/env python3
"""
戰鬥結果查看器

用於查看戰鬥記錄的簡單命令行工具。
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / 'src'))

from src.utils.battle_logger import battle_logger
from src.utils.console_manager import console_manager


def show_recent_battles(count: int = 10):
    """顯示最近的戰鬥記錄"""
    recent = battle_logger.get_recent_results(count)
    
    if not recent:
        console_manager.print_info("沒有找到戰鬥記錄")
        return
    
    console_manager.print_header(f"最近 {len(recent)} 場戰鬥")
    console_manager.print_info("-" * 80)
    
    for battle in recent:
        result_color = "green" if battle['result'] == 'win' else "red"
        result_text = "勝利" if battle['result'] == 'win' else "失敗"
        
        print(f"[{result_color}]{result_text}[/{result_color}] "
              f"{battle['timestamp']} vs {battle['opponent']} "
              f"({battle['final_score']}) "
              f"{battle['duration_turns']}回合")


def show_summary():
    """顯示戰鬥統計摘要"""
    summary = battle_logger.get_win_rate_summary()
    
    if summary['total'] == 0:
        console_manager.print_info("沒有找到戰鬥記錄")
        return
    
    console_manager.print_header("戰鬥統計摘要")
    console_manager.print_info(f"總場次: {summary['total']}")
    console_manager.print_info(f"勝利: {summary['wins']}")
    console_manager.print_info(f"失敗: {summary['losses']}")
    console_manager.print_info(f"勝率: {summary['win_rate']}%")


def main():
    """主函數"""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'recent':
            count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
            show_recent_battles(count)
        elif command == 'summary':
            show_summary()
        else:
            print("用法:")
            print("  python view_battle_results.py recent [數量] - 顯示最近的戰鬥記錄")
            print("  python view_battle_results.py summary - 顯示統計摘要")
    else:
        # 預設顯示摘要和最近10場戰鬥
        show_summary()
        print()
        show_recent_battles(10)


if __name__ == "__main__":
    main()