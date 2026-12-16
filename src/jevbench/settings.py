"""Runtime settings, read from the environment and an optional .env file."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    openrouter_api_key: str = ""
    typesafe_api_key: str = ""
    jev_backend: Literal["openrouter", "typesafe"] = "openrouter"
    jev_model: str = "typesafe/jev-1.14"

    openrouter_base_url: str = "https://openrouter.ai/api"
    typesafe_base_url: str = "https://api.typesafe.ai"

    request_timeout_s: float = 120.0
    max_retries: int = 6

    data_dir: Path = ROOT / "data"
    runs_dir: Path = ROOT / "runs"
    results_dir: Path = ROOT / "results"
    cache_dir: Path = ROOT / "cache"
    configs_dir: Path = ROOT / "configs"


def get_settings() -> Settings:
    return Settings()
