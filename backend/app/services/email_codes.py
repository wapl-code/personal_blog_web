import secrets
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.security import (
    hash_password,
    normalize_email,
    verify_dummy_password,
    verify_password,
)
from app.models import EmailCode

EMAIL_CODE_TTL_MINUTES = 10
EMAIL_CODE_MAX_ATTEMPTS = 5


class EmailCodePurpose(StrEnum):
    REGISTER = "register"
    LOGIN = "login"
    RESET_PASSWORD = "reset_password"


def generate_email_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def issue_email_code(
    session: Session,
    *,
    email: str,
    purpose: EmailCodePurpose,
    request_ip: str | None,
) -> tuple[str, EmailCode]:
    email = normalize_email(email)
    now = datetime.now(UTC)
    session.execute(
        update(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == purpose.value,
            EmailCode.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )

    code = generate_email_code()
    email_code = EmailCode(
        email=email,
        purpose=purpose.value,
        code_hash=hash_password(code),
        expires_at=now + timedelta(minutes=EMAIL_CODE_TTL_MINUTES),
        request_ip=request_ip,
    )
    session.add(email_code)
    session.flush()
    return code, email_code


def verify_email_code(
    session: Session,
    *,
    email: str,
    purpose: EmailCodePurpose,
    code: str,
) -> bool:
    email = normalize_email(email)
    now = datetime.now(UTC)
    email_code = session.scalar(
        select(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == purpose.value,
            EmailCode.consumed_at.is_(None),
        )
        .order_by(EmailCode.created_at.desc(), EmailCode.id.desc())
        .limit(1)
        .with_for_update()
    )
    if (
        email_code is None
        or email_code.expires_at <= now
        or email_code.attempts >= EMAIL_CODE_MAX_ATTEMPTS
    ):
        verify_dummy_password(code)
        return False

    if not verify_password(code, email_code.code_hash):
        email_code.attempts += 1
        # 失败次数需要独立保留，不能随请求异常一起回滚。
        session.commit()
        return False

    email_code.consumed_at = now
    session.flush()
    return True
