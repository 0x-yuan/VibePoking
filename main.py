#!/usr/bin/env python3
"""
VibePokingAgent - Main Entry Point

Main application for Pokemon AI battles with detailed recording and human opponent matching.
Connects to Pokemon Showdown servers and executes battles based on configuration settings.
"""

import asyncio
import sys
import argparse
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config.settings import settings
from src.components.pokechamp_player_component import PokeChampLLMMinimaxPlayer
from src.services.llm_provider.langchain import LangChainLLMProvider
from src.services.llm_provider.base import StubLLMProvider
from src.components.teambuilder_component import CustomTeamBuilder
from src.utils.console_manager import console_manager
from src.utils.battle_logger import battle_logger
from poke_env import AccountConfiguration
from poke_env.ps_client.server_configuration import ServerConfiguration

# Server configuration - Always use PokeAgent
SERVER_CONFIG = ServerConfiguration(
    "wss://pokeagentshowdown.com/showdown/websocket", 
    "https://play.pokemonshowdown.com/action.php?",
)

# Default team configuration
TEAM = """Starmie  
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


async def run_battles(
    num_battles: int,
    model_name: str = "stub",
    battle_format: str = "gen1ou"
) -> None:
    """Run battles against human opponents with detailed recording
    
    Args:
        num_battles: Number of battles to run
        model_name: Model to use ("gpt-4", "gpt-3.5-turbo", "stub", etc.)
        battle_format: Pokemon battle format
    """
    console_manager.print_header("🎮 VibePokingAgent - Battle Execution")
    
    # Always use PokeAgent server
    server_config = SERVER_CONFIG
    console_manager.print_info("🌐 Connecting to PokeAgent server")
    
    # Configure LLM based on model name
    if model_name.lower() == "stub":
        console_manager.print_info("🤖 Using Stub LLM for consistent testing")
        llm_provider = StubLLMProvider()
    elif model_name.lower() in ["gpt-4", "gpt-3.5-turbo", "gpt-4-turbo"]:
        console_manager.print_info(f"🧠 Using {model_name} for strategic decisions")
        llm_provider = LangChainLLMProvider()
        # TODO: Pass model_name to LangChainLLMProvider for specific model selection
    else:
        console_manager.print_error(f"❌ Unsupported model: {model_name}")
        console_manager.print_info("💡 Supported models: gpt-4, gpt-3.5-turbo, gpt-4-turbo, stub")
        return
    
    # Create team builder
    teambuilder = CustomTeamBuilder(TEAM)
    
    # Create AI player
    ai_player = PokeChampLLMMinimaxPlayer(
        account_configuration=AccountConfiguration(settings.showdown_username, settings.showdown_password),
        server_configuration=server_config,
        battle_format=battle_format,
        max_concurrent_battles=settings.max_concurrent_battles,
        llm_provider=llm_provider,
        team=teambuilder
    )
    
    console_manager.print_success("✅ AI Player initialized successfully")
    console_manager.print_info(f"👤 Account: {settings.showdown_username}")
    console_manager.print_info(f"🧠 Model: {model_name}")
    console_manager.print_info(f"🎯 Format: {battle_format}")
    console_manager.print_info(f"🎲 Target battles: {num_battles}")
    console_manager.print_info("📊 Detailed recording enabled - all battles will be saved to records/")
    
    try:
        # Execute battles against human opponents via ladder
        for battle_num in range(1, num_battles + 1):
            console_manager.print_info(f"\n🔍 Battle {battle_num}/{num_battles} - Searching for human opponent...")
            
            # Use ladder system to match against real human players
            await ai_player.ladder(1)
            
            # Show intermediate results
            wins = ai_player.n_won_battles
            total = ai_player.n_finished_battles
            losses = total - wins
            win_rate = (wins / total * 100) if total > 0 else 0
            
            console_manager.print_info(f"📊 Current Stats: {wins}W-{losses}L ({win_rate:.1f}% win rate)")
        
        # Final results summary
        final_wins = ai_player.n_won_battles
        final_total = ai_player.n_finished_battles
        final_losses = final_total - final_wins
        final_win_rate = (final_wins / final_total * 100) if final_total > 0 else 0
        
        console_manager.print_header("🏆 Battle Results Summary")
        console_manager.print_success(f"Battles Completed: {final_total}")
        console_manager.print_success(f"Wins: {final_wins}")
        console_manager.print_success(f"Losses: {final_losses}")
        console_manager.print_success(f"Win Rate: {final_win_rate:.1f}%")
        
        # Show battle log summary
        summary = battle_logger.get_win_rate_summary()
        console_manager.print_info(f"\n📈 Overall Statistics (including previous battles):")
        console_manager.print_info(f"Total recorded battles: {summary['total']}")
        console_manager.print_info(f"Overall win rate: {summary['win_rate']}%")
        console_manager.print_info(f"📁 Battle records saved in: logs/battle_results.csv")
        console_manager.print_info(f"📊 Detailed records saved in: records/")
        
        # Performance assessment
        if final_win_rate >= 60:
            console_manager.print_success("🌟 EXCELLENT - Strong performance against human players!")
        elif final_win_rate >= 40:
            console_manager.print_success("✅ GOOD - Competitive against human players")
        elif final_win_rate >= 25:
            console_manager.print_info("👍 FAIR - Holding own against experienced players")
        else:
            console_manager.print_info("🔧 LEARNING - Room for strategy improvement")
        
    except KeyboardInterrupt:
        console_manager.print_info("\n⏹️ Battles interrupted by user")
        
    except Exception as e:
        console_manager.print_error(f"❌ Error during battles: {e}")
        console_manager.print_info("💡 This might be due to:")
        console_manager.print_info("   - Network connectivity issues")
        console_manager.print_info("   - Pokemon Showdown server maintenance")
        console_manager.print_info("   - Invalid credentials in .env file")
        
    finally:
        try:
            console_manager.print_info("\n🔌 Disconnecting from server...")
            ai_player.close()
        except:
            pass


def create_arg_parser():
    """Create argument parser for command line interface"""
    parser = argparse.ArgumentParser(
        description="VibePokingAgent - Pokemon AI Battle System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --battles 5                     # 5 battles with default settings
  python main.py --battles 10 --model gpt-4      # 10 battles with GPT-4
  python main.py --model gpt-3.5-turbo --battles 3   # 3 battles with GPT-3.5
  python main.py --format gen8ou --battles 5     # 5 battles in Gen 8 OU format
        """
    )
    
    parser.add_argument(
        '--battles', '-b',
        type=int,
        default=3,
        help='Number of battles to run (default: 3)'
    )
    
    parser.add_argument(
        '--model', '-m',
        default='stub',
        help='AI model to use: gpt-4, gpt-3.5-turbo, gpt-4-turbo, stub (default: stub)'
    )
    
    parser.add_argument(
        '--format', '-f',
        default='gen1ou',
        help='Pokemon battle format (default: gen1ou)'
    )
    
    parser.add_argument(
        '--analysis', '-a',
        action='store_true',
        help='Show analysis of previous battles and exit'
    )
    
    return parser


async def main():
    """Main entry point for VibePokingAgent"""
    parser = create_arg_parser()
    args = parser.parse_args()
    
    # Show analysis if requested
    if args.analysis:
        console_manager.print_header("📊 Battle Analysis")
        import subprocess
        subprocess.run([sys.executable, "view_battle_results.py"])
        return
    
    # Validate environment
    try:
        # Check if credentials are available
        if not settings.showdown_username or not settings.showdown_password:
            console_manager.print_error("❌ Missing credentials in .env file!")
            console_manager.print_info("💡 Please ensure SHOWDOWN_USERNAME and SHOWDOWN_PASSWORD are set")
            return
            
        if args.model.startswith("gpt-") and not settings.openai_api_key:
            console_manager.print_error(f"❌ Missing OpenAI API key for {args.model}!")
            console_manager.print_info("💡 Please set OPENAI_API_KEY in .env file or use --model stub")
            return
            
    except Exception as e:
        console_manager.print_error(f"❌ Configuration error: {e}")
        return
    
    # Display configuration
    console_manager.print_info(f"⚙️ Configuration:")
    console_manager.print_info(f"   AI Model: {args.model}")
    console_manager.print_info(f"   Battle Format: {args.format}")
    console_manager.print_info(f"   Number of Battles: {args.battles}")
    console_manager.print_info(f"   Account: {settings.showdown_username}")
    console_manager.print_info(f"   Server: PokeAgent Showdown")
    
    # Confirmation prompt
    if args.battles > 5:
        console_manager.print_info(f"⚠️  {args.battles} battles may take significant time")
        try:
            response = input("Continue? (y/N): ")
            if response.lower() != 'y':
                console_manager.print_info("🛑 Cancelled by user")
                return
        except:
            # In non-interactive environments, proceed automatically
            pass
    
    # Execute battles
    await run_battles(
        num_battles=args.battles,
        model_name=args.model,
        battle_format=args.format
    )


if __name__ == "__main__":
    asyncio.run(main())