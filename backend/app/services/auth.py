import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import (
    generate_session_token,
    hash_session_token,
    normalize_email,
    verify_dummy_password,
    verify_password,
)
from app.models import AuthSession, User


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    user: User
    auth_session: AuthSession


def default_display_name() -> str:
    # 显示名称对其他用户可见，不能从邮箱推出。
    return f"访客{secrets.token_hex(3)}"


def authenticate_user(session: Session, email: str, password: str) -> User | None:
    user = session.scalar(select(User).where(User.email == normalize_email(email)))
    if user is None:
        verify_dummy_password(password)
        return None

    password_matches = verify_password(password, user.password_hash)
    if not password_matches or not user.is_active or user.email_verified_at is None:
        return None
    return user


def create_auth_session(session: Session, user: User, ttl_days: int) -> str:
    token = generate_session_token()
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_session_token(token),
            expires_at=datetime.now(UTC) + timedelta(days=ttl_days),
        )
    )
    return token


def find_authenticated_session(
    session: Session, token: str
) -> AuthenticatedSession | None:
    row = session.execute(
        select(AuthSession, User)
        .join(User, User.id == AuthSession.user_id)
        .where(
            AuthSession.token_hash == hash_session_token(token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.now(),
            User.is_active.is_(True),
            User.email_verified_at.is_not(None),
        )
    ).first()
    if row is None:
        return None

    auth_session, user = row
    return AuthenticatedSession(user=user, auth_session=auth_session)
