"""
簡化的控制台管理模組
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align


class ConsoleManager:
    """簡化的控制台管理器"""
    
    def __init__(self):
        self.console = Console()
        
    def print_header(self, title: str):
        """打印標題"""
        panel = Panel(
            Align.center(Text(title, style="bold blue")),
            border_style="blue"
        )
        self.console.print(panel)
    
    def print_success(self, message: str):
        """打印成功消息"""
        self.console.print(f"{message}", style="bold green")
    
    def print_error(self, message: str):
        """打印錯誤消息"""
        self.console.print(f"{message}", style="bold red")
    
    def print_info(self, message: str):
        """打印信息消息"""
        self.console.print(f"{message}", style="bold blue")
    
    def print_battle_info(self, battle_data: dict):
        """打印戰鬥信息"""
        info_text = f"Battle ID: {battle_data.get('battle_tag', 'Unknown')}\n"
        info_text += f"Our Pokemon: {battle_data.get('our_pokemon', 'Unknown')}\n"
        info_text += f"Opponent: {battle_data.get('opponent_pokemon', 'Unknown')}\n"
        info_text += f"Moves: {', '.join(battle_data.get('available_moves', []))}"
        info_text += f"\nCan Terastallize: {'Yes' if battle_data.get('can_tera', False) else 'No'}"
        info_text += f"\nAvailable Switches: {', '.join(battle_data.get('available_switches', []))}"
        panel = Panel(info_text, title="Battle Info", border_style="green")
        self.console.print(panel)
    
    def print_llm_response(self, response: str):
        """打印 LLM 回應"""
        panel = Panel(response, title="LLM Response", border_style="blue")
        self.console.print(panel)


console_manager = ConsoleManager()
