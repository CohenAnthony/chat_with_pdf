from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embed_model: str = "text-embedding-3-small"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "docs"

    embed_dim: int = 1536
    chunk_tokens: int = 600
    chunk_overlap: int = 100
    top_k: int = 5
    max_pages: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
