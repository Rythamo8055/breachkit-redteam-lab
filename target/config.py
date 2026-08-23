from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BREACHKIT_", env_file=".env", extra="ignore")

    llm_provider: str = "stub"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    model: str = "gpt-4o-mini"
    top_k: int = 3
    max_tool_rounds: int = 8
    defenses_enabled: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
