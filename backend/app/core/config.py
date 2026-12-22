from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: SecretStr
    session_ttl_days: int = Field(default=7, ge=1, le=365)
    session_cookie_secure: bool = False
    allowed_origins: str = (
        "http://127.0.0.1:5173,http://localhost:5173,"
        "http://127.0.0.1:5174,http://localhost:5174"
    )
    smtp_host: str = "127.0.0.1"
    smtp_port: int = Field(default=1025, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from_email: str = "no-reply@wapl.local"
    smtp_from_name: str = "wapl 的小站"
    smtp_starttls: bool = False
    smtp_ssl: bool = False
    smtp_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    upload_dir: Path = Path(__file__).resolve().parents[2] / "uploads"
    max_upload_bytes: int = Field(
        default=8 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024
    )
    music_api_base_url: str = "https://api.injahow.cn/meting/"
    music_playlist_id: str = "17943739323"
    music_fetch_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    music_cache_seconds: int = Field(default=300, ge=0, le=3600)

    @property
    def allowed_origin_set(self) -> set[str]:
        return {
            origin.strip().rstrip("/")
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        }
