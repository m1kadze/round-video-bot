from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: SecretStr
    database_path: Path = Path("data/bot.sqlite3")
    workdir: Path = Path("data/work")
    max_input_mb: int = 20
    video_note_size: int = 480
    job_ttl_minutes: int = 60
    log_level: str = "INFO"

    @field_validator("max_input_mb", "video_note_size", "job_ttl_minutes")
    @classmethod
    def positive_value(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Must be greater than zero")
        return value

    def prepare_directories(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.workdir.mkdir(parents=True, exist_ok=True)

    @property
    def input_download_limit_mb(self) -> int:
        return min(self.max_input_mb, 20)
