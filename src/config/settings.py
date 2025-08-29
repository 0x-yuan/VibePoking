"""
Configuration settings using Pydantic Settings
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal


class Settings(BaseSettings):
    """Application settings"""
    
    # OpenAI API Configuration
    openai_api_key: str = Field(..., description="OpenAI API key")
    
    # PokeAgent Configuration  
    showdown_username: str = Field(..., description="PokeAgent username")
    showdown_password: str = Field(..., description="PokeAgent password")
    
    # Server Configuration
    default_server: Literal["PokeAgent", "Localhost"] = Field(
        default="PokeAgent", 
        description="Default server to connect to"
    )
    
    # Battle Configuration
    default_battles: int = Field(default=1, description="Default number of battles")
    battle_format: str = Field(default="gen1ou", description="Pokemon battle format")
    max_concurrent_battles: int = Field(default=0, description="Maximum concurrent battles")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()