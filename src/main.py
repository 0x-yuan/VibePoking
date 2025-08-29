"""
VibePokingAgent - Simple Main
"""

import asyncio
from src.config.settings import settings
from src.components.pokechamp_player_component import PokeChampLLMMinimaxPlayer
from src.services.llm_provider.langchain import LangChainLLMProvider
from src.utils.console_manager import console_manager
from src.utils.interactive_menu import interactive_menu
from src.components.teambuilder_component import CustomTeamBuilder
from poke_env import AccountConfiguration
from poke_env.ps_client.server_configuration import ServerConfiguration

PokeAgentServerConfiguration = ServerConfiguration(
    "wss://pokeagentshowdown.com/showdown/websocket",
    "https://play.pokemonshowdown.com/action.php?",
)

LocalhostServerConfiguration = ServerConfiguration(
    "ws://localhost:8000/showdown/websocket",
    "https://play.pokemonshowdown.com/action.php?",
)

TEAM_1 = """Starmie  
Ability: Illuminate  
- Blizzard  
- Psychic  
- Thunder Wave  
- Recover  

Exeggutor  
Ability: Chlorophyll  
- Sleep Powder  
- Psychic  
- Double-Edge  
- Explosion  

Alakazam  
Ability: Synchronize  
- Psychic  
- Seismic Toss  
- Thunder Wave  
- Recover  

Chansey  
Ability: Natural Cure  
- Ice Beam  
- Thunderbolt  
- Thunder Wave  
- Soft-Boiled  

Snorlax  
Ability: Immunity  
- Body Slam  
- Reflect  
- Hyper Beam  
- Rest  

Tauros  
Ability: Intimidate  
- Body Slam  
- Hyper Beam  
- Blizzard  
- Earthquake"""

async def run_battle(n_battles: int = None, server_config: str = None):
    """Run battle"""
    try:
        # Use default values from settings if not provided
        n_battles = n_battles or settings.default_battles
        server_config = server_config or settings.default_server
        
        console_manager.print_info("Creating players...")
        
        # 選擇服務器配置
        server_configuration = PokeAgentServerConfiguration if server_config == "PokeAgent" else LocalhostServerConfiguration
        console_manager.print_info(f"Using {server_config} server")
        
        # 創建使用您自定義團隊的 teambuilder
        teambuilder = CustomTeamBuilder(TEAM_1)
        
        player = PokeChampLLMMinimaxPlayer(
            account_configuration=AccountConfiguration(settings.showdown_username, settings.showdown_password),
            server_configuration=server_configuration,
            battle_format=settings.battle_format,
            max_concurrent_battles=settings.max_concurrent_battles,
            llm_provider=LangChainLLMProvider(),
            team=teambuilder
        )
        
        console_manager.print_success("Players created!")
        console_manager.print_info(f"Starting {n_battles} battles...")

        for _ in range(n_battles//4):
            await player.ladder(4)
        await player.ladder(n_battles%4)

        console_manager.print_success(f"Battle complete! Wins: {player.n_won_battles}/{player.n_finished_battles}")

    except Exception as e:
        console_manager.print_error(f"Battle failed: {e}")


async def main():
    """Main function"""
    console_manager.print_header("🎮 VibePokingAgent")
    
    while True:
        try:
            action = interactive_menu.show_main_menu()
            
            if action == 'Start Battle':
                config = interactive_menu.show_battle_config()
                if config:
                    await run_battle(config['battles'], config['server'])
                else:
                    console_manager.print_info("Config cancelled")

            elif action == 'Exit':
                if interactive_menu.show_confirmation("Exit?"):
                    break

        except KeyboardInterrupt:
            console_manager.print_info("\nInterrupted")
            if interactive_menu.show_confirmation("Exit?"):
                break
        except Exception as e:
            console_manager.print_error(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
