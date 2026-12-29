import re
import unicodedata
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
)

MAX_DISPLAY_NAME_LENGTH = 50

# 显示为空白或完全不可见，但不属于空白、控制或格式类别的字符。
_INVISIBLE_CHARACTERS = re.compile(
    "[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2800\u3164\ufe00-\ufe0e\uffa0"
    "\U000e0100-\U000e01ef]"
)
_EMOJI = "\u2190-\u2bff\U0001f000-\U0001faff"
# 彩色样式符只在表情之后或数字键帽（1️⃣）里有作用。
_STRAY_EMOJI_STYLE = re.compile(f"(?<![{_EMOJI}])\ufe0f(?!\u20e3)")
# 组合表情靠零宽连接符连接，只在两个表情之间保留。
_STRAY_JOINER = re.compile(f"(?<![{_EMOJI}\ufe0f])\u200d|\u200d(?![{_EMOJI}])")


def clean_display_name(value: str) -> str:
    """去掉控制、双向排版和不可见字符，避免用看不见的差别冒充他人。"""
    # 先把换行等空白换成空格，否则会被当作控制字符删掉。
    value = " ".join(value.split())
    value = "".join(
        character
        for character in value
        if character == "\u200d"
        or unicodedata.category(character) not in ("Cc", "Cf", "Cs")
    )
    value = _INVISIBLE_CHARACTERS.sub("", value)
    value = _STRAY_EMOJI_STYLE.sub("", value)
    value = _STRAY_JOINER.sub("", value)
    # 去掉字符后，两侧的空格可能连在一起。
    return " ".join(value.split())


def _clean_name_input(value: Any) -> Any:
    return clean_display_name(value) if isinstance(value, str) else value


def _encodable_secret(value: SecretStr) -> SecretStr:
    try:
        value.get_secret_value().encode("utf-8")
    except UnicodeEncodeError:
        # 不保留原异常，它会带上密码内容。
        raise ValueError("包含无法识别的字符") from None
    return value


DisplayName = Annotated[
    str,
    BeforeValidator(_clean_name_input),
    Field(max_length=MAX_DISPLAY_NAME_LENGTH),
]
CurrentPassword = Annotated[
    SecretStr, Field(min_length=1, max_length=256), AfterValidator(_encodable_secret)
]
NewPassword = Annotated[
    SecretStr, Field(min_length=8, max_length=128), AfterValidator(_encodable_secret)
]


class EmailOnlyRequest(BaseModel):
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class EmailCodeRequest(EmailOnlyRequest):
    code: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")

    @field_validator("code", mode="before")
    @classmethod
    def strip_code(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class PasswordLoginRequest(EmailOnlyRequest):
    password: CurrentPassword


class RegisterRequest(EmailCodeRequest):
    password: NewPassword
    display_name: DisplayName | None = None


class EmailCodeLoginRequest(EmailCodeRequest):
    pass


class PasswordResetRequest(EmailCodeRequest):
    new_password: NewPassword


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
