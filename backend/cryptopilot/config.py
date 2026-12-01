from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Live trading deliberately cannot be enabled."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="CRYPTOPILOT_",
        extra="ignore",
    )

    env: str = "development"
    allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    request_timeout_ms: int = Field(default=10_000, ge=1_000, le=30_000)
    paper_starting_balance: float = Field(default=10_000, gt=0)
    max_paper_order_value: float = Field(default=2_500, gt=0)
    paper_database_path: str = "runtime/cryptopilot.sqlite3"
    live_trading: bool = False

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("live_trading")
    @classmethod
    def reject_live_trading(cls, value: bool) -> bool:
        if value:
            raise ValueError("Live trading is intentionally unavailable in this release")
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()
