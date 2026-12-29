from pydantic import BaseModel

from app.schemas.auth import CurrentPassword, DisplayName, NewPassword


class AccountProfileUpdate(BaseModel):
    # 清理后为空时由接口返回 ACCOUNT_NAME_EMPTY。
    display_name: DisplayName


class AccountPasswordChange(BaseModel):
    current_password: CurrentPassword
    new_password: NewPassword
