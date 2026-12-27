from __future__ import annotations

import secrets
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AgentMesh"
    environment: str = "DEMO / LOCAL"
    database_url: str = "sqlite:///./agentmesh.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    operator_secret: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    initial_reputation: float = 70.0
    reward_verified_task: float = 5.0
    reward_high_quality: float = 3.0
    penalty_failed_task: float = -8.0
    penalty_impersonation: float = -25.0
    penalty_review_manipulation: float = -15.0

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def effective_operator_secret(self) -> str:
        if self.operator_secret:
            return self.operator_secret
        return _EPHEMERAL_SECRET


_EPHEMERAL_SECRET = secrets.token_hex(32)


@lru_cache
def get_settings() -> Settings:
    return Settings()
