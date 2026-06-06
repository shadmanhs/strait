"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://agentlens:agentlens@localhost:5432/agentlens"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "change-me-in-production"
    cors_origins: list[str] = ["http://localhost:3000"]
    api_prefix: str = "/v1"

    model_config = {"env_prefix": "AGENTLENS_", "env_file": ".env"}


settings = Settings()
