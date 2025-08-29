"""
簡化的交互式菜單模組
"""

import inquirer
from src.utils.console_manager import console_manager


class InteractiveMenu:
    """簡化的交互式菜單管理器"""
    
    def __init__(self):
        self.console = console_manager
    
    def show_main_menu(self) -> str:
        """顯示主菜單"""
        questions = [
            inquirer.List(
                'action',
                message="Select action",
                choices=[
                    'Start Battle',
                    'Exit'
                ],
                default='Start Battle'
            )
        ]
        
        answers = inquirer.prompt(questions)
        return answers['action'] if answers else 'Exit'
    
    def show_battle_config(self) -> dict:
        """顯示戰鬥配置"""
        questions = [
            inquirer.List(
                'server',
                message="Select server",
                choices=[
                    'PokeAgent',
                    'Localhost'
                ],
                default='PokeAgent'
            ),
            inquirer.Text(
                'battles',
                message="Number of battles",
                default="1"
            )
        ]
        
        answers = inquirer.prompt(questions)
        if not answers:
            return {}
        
        return {
            'server': answers.get('server', 'PokeAgent'),
            'battles': int(answers.get('battles', 1))
        }
    
    def show_confirmation(self, message: str) -> bool:
        """顯示確認對話框"""
        questions = [
            inquirer.Confirm(
                'confirm',
                message=message,
                default=True
            )
        ]
        
        answers = inquirer.prompt(questions)
        return answers['confirm'] if answers else True


interactive_menu = InteractiveMenu()
