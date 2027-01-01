import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from email_validator import EmailNotValidError, validate_email
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_MUSIC_VIDEO_PATTERN = re.compile(r"\s*(\d+)\s*:\s*(BV[0-9A-Za-z]{10})\s*", re.ASCII)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    # development 提供 /docs；production 关闭接口文档并检查不安全的配置。
    app_env: Literal["development", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: SecretStr
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=50)
    # 关闭后不再接受新用户注册，已有用户不受影响。
    registration_enabled: bool = True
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
    # 收到新留言时通知的邮箱，留空表示不通知。
    guestbook_notify_email: str = ""
    upload_dir: Path = Path(__file__).resolve().parents[2] / "uploads"
    max_upload_bytes: int = Field(
        default=8 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024
    )
    # 歌单、歌词和播放地址优先直连网易云。
    music_netease_base_url: str = "https://music.163.com"
    # 直连失败时使用的 Meting 兼容接口，留空表示不用备用接口。
    music_api_base_url: str = "https://api.injahow.cn/meting/"
    music_playlist_id: str = "17943739323"
    music_fetch_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    music_cache_seconds: int = Field(default=300, ge=0, le=3600)
    # 只能试听的歌曲对应的 B 站视频：歌曲 ID:BV 号，多个用逗号分隔。
    music_videos: str = "2082229673:BV1V9dABuEQ4,101820:BV1modgBJEEN"

    @field_validator("guestbook_notify_email")
    @classmethod
    def check_notify_email(cls, value: str) -> str:
        value = value.strip()
        if not value:
            return ""
        try:
            return validate_email(value, check_deliverability=False).normalized
        except EmailNotValidError as exc:
            raise ValueError("邮箱格式不正确") from exc

    @property
    def allowed_origin_set(self) -> set[str]:
        return {
            origin.strip().rstrip("/")
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        }

    @property
    def music_video_map(self) -> dict[str, str]:
        """歌曲 ID 到 BV 号；格式不对的项直接忽略。"""
        matches = map(_MUSIC_VIDEO_PATTERN.fullmatch, self.music_videos.split(","))
        return {match[1]: match[2] for match in matches if match}

    def configuration_warnings(self) -> list[str]:
        """列出不安全或容易漏改的配置；只说明问题，不包含配置的值。"""
        origins = self.allowed_origin_set
        has_https = any(origin.startswith("https://") for origin in origins)
        production = self.app_env == "production"
        warnings: list[str] = []
        if has_https and not production:
            warnings.append(
                "ALLOWED_ORIGINS 使用 HTTPS，但 APP_ENV 不是 production，接口文档仍然开放"
            )
        if (production or has_https) and not self.session_cookie_secure:
            warnings.append(
                "SESSION_COOKIE_SECURE 未启用，登录 Cookie 可能通过 HTTP 明文传输；"
                "启用 HTTPS 后应改为 true"
            )
        if production:
            if any(origin.startswith("http://") for origin in origins):
                warnings.append("ALLOWED_ORIGINS 包含 HTTP 地址，启用 HTTPS 后应移除")
            if any(
                urlsplit(origin).hostname in ("localhost", "127.0.0.1", "::1")
                for origin in origins
            ):
                warnings.append("ALLOWED_ORIGINS 包含本机地址，正式环境应只保留站点域名")
            if not origins:
                warnings.append("ALLOWED_ORIGINS 为空，浏览器中的登录和保存都会被拒绝")
        entries = [item for item in self.music_videos.split(",") if item.strip()]
        if not all(map(_MUSIC_VIDEO_PATTERN.fullmatch, entries)):
            warnings.append("MUSIC_VIDEOS 中有格式不对的项，应为 歌曲ID:BV号")
        if self.smtp_ssl and self.smtp_starttls:
            warnings.append("SMTP_SSL 与 SMTP_STARTTLS 不能同时启用，验证码邮件会发送失败")
        return warnings
