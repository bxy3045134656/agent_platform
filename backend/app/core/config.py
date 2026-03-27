"""AgentHub Configuration"""
import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AgentHub"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./agenthub.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM
    DEFAULT_MODEL: str = "gpt-4o"
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    LITELLM_MASTER_KEY: Optional[str] = None

    # Agent
    MAX_AGENTS_PER_TEAM: int = 8
    MAX_CONCURRENT_TASKS: int = 5
    AGENT_MAX_TOKENS: int = 4096
    AGENT_TEMPERATURE: float = 0.7

    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
