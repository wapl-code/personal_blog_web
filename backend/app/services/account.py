import logging
import mimetypes
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.models import AuthSession, User
from app.services.media import detect_image_type

logger = logging.getLogger(__name__)


class AccountNameEmpty(Exception):
    pass


class InvalidCurrentPassword(Exception):
    pass


class PasswordUnchanged(Exception):
    pass


class AvatarTooLarge(Exception):
    pass


class AvatarTypeInvalid(Exception):
    pass


class AvatarNotFound(Exception):
    pass


def update_display_name(
    session: Session, user: User, display_name: str
) -> User:
    display_name = display_name.strip()
    if not display_name:
        raise AccountNameEmpty()
    user.display_name = display_name
    session.commit()
    session.refresh(user)
    return user


def change_password(
    session: Session,
    user: User,
    current_session: AuthSession,
    current_password: str,
    new_password: str,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise InvalidCurrentPassword()
    if verify_password(new_password, user.password_hash):
        raise PasswordUnchanged()
    user.password_hash = hash_password(new_password)
    session.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user.id,
            AuthSession.id != current_session.id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
    )
    session.commit()


def _avatar_root(settings: Settings) -> Path:
    root = Path(settings.upload_dir) / "avatars"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _avatar_path(settings: Settings, stored_name: str) -> Path:
    root = _avatar_root(settings).resolve()
    path = (root / stored_name).resolve()
    if root not in path.parents or not path.is_file():
        raise AvatarNotFound()
    return path


def avatar_file_path(settings: Settings, user: User) -> Path:
    if not user.avatar_stored_name:
        raise AvatarNotFound()
    return _avatar_path(settings, user.avatar_stored_name)


def avatar_media_type(user: User) -> str:
    if user.avatar_stored_name:
        guessed, _ = mimetypes.guess_type(user.avatar_stored_name)
        if guessed:
            return guessed
    return "application/octet-stream"


def save_avatar(
    session: Session,
    settings: Settings,
    user: User,
    data: bytes,
) -> User:
    if len(data) > settings.max_upload_bytes:
        raise AvatarTooLarge()
    detected = detect_image_type(data)
    if detected is None:
        raise AvatarTypeInvalid()
    _, extension = detected
    stored_name = f"{user.id}-{uuid4().hex}{extension}"
    path = _avatar_root(settings) / stored_name
    path.write_bytes(data)
    previous_name = user.avatar_stored_name
    user.avatar_stored_name = stored_name
    try:
        session.commit()
    except Exception:
        session.rollback()
        path.unlink(missing_ok=True)
        raise
    session.refresh(user)
    if previous_name:
        try:
            _avatar_path(settings, previous_name).unlink(missing_ok=True)
        except (AvatarNotFound, OSError):
            logger.warning("清理旧头像失败：%s", previous_name)
    return user


def remove_avatar(session: Session, settings: Settings, user: User) -> User:
    previous_name = user.avatar_stored_name
    user.avatar_stored_name = None
    session.commit()
    session.refresh(user)
    if previous_name:
        try:
            _avatar_path(settings, previous_name).unlink(missing_ok=True)
        except (AvatarNotFound, OSError):
            logger.warning("清理旧头像失败：%s", previous_name)
    return user
