from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator


class EmailOnlyRequest(BaseModel):
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class EmailCodeRequest(EmailOnlyRequest):
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

    @field_validator("code", mode="before")
    @classmethod
    def strip_code(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class PasswordLoginRequest(EmailOnlyRequest):
    password: SecretStr = Field(min_length=1, max_length=256)


class RegisterRequest(EmailCodeRequest):
    password: SecretStr = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=50)

    @field_validator("display_name", mode="before")
    @classmethod
    def strip_display_name(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        stripped = value.strip()
        return stripped or None


class EmailCodeLoginRequest(EmailCodeRequest):
    pass


class PasswordResetRequest(EmailCodeRequest):
    new_password: SecretStr = Field(min_length=8, max_length=128)


class CodeAcceptedResponse(BaseModel):
    status: Literal["accepted"] = "accepted"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    role: str
    avatar_url: str | None
    created_at: datetime
