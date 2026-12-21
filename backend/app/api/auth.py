import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_auth,
    get_current_user,
    get_email_sender,
    verify_request_source,
)
from app.core.config import Settings
from app.core.errors import api_error
from app.core.security import SESSION_COOKIE_NAME, hash_password, normalize_email
from app.db.session import get_session
from app.models import AuthSession, EmailCode, User
from app.schemas.auth import (
    CodeAcceptedResponse,
    EmailCodeLoginRequest,
    EmailOnlyRequest,
    PasswordLoginRequest,
    PasswordResetRequest,
    RegisterRequest,
    UserResponse,
)
from app.services.auth import (
    AuthenticatedSession,
    authenticate_user,
    create_auth_session,
)
from app.services.email import EmailDeliveryError, SmtpEmailSender
from app.services.email_codes import (
    EmailCodePurpose,
    issue_email_code,
    verify_email_code,
)
from app.services.rate_limit import consume_rate_limit

logger = logging.getLogger(__name__)

EMAIL_CODE_RESEND_SECONDS = 60
EMAIL_CODE_EMAIL_HOURLY_LIMIT = 5
EMAIL_CODE_IP_HOURLY_LIMIT = 20
EMAIL_CODE_HOURLY_WINDOW_SECONDS = 60 * 60
PASSWORD_LOGIN_LIMIT = 10
PASSWORD_LOGIN_IP_LIMIT = 30
PASSWORD_LOGIN_WINDOW_SECONDS = 15 * 60

router = APIRouter(
    prefix="/auth",
    tags=["认证"],
    dependencies=[Depends(verify_request_source)],
)


def set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.session_ttl_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(
    session: Session,
    *,
    action: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> None:
    allowed = consume_rate_limit(
        session,
        action=action,
        identifier=identifier,
        limit=limit,
        window_seconds=window_seconds,
    )
    # 即使被限流也要保留本次计数，避免请求异常导致计数回滚。
    session.commit()
    if not allowed:
        raise api_error(429, "RATE_LIMITED", "操作过于频繁，请稍后再试")


def check_code_send_limits(
    session: Session,
    *,
    email: str,
    purpose: EmailCodePurpose,
    request_ip: str,
) -> None:
    enforce_rate_limit(
        session,
        action=f"email_code_cooldown:{purpose.value}",
        identifier=email,
        limit=1,
        window_seconds=EMAIL_CODE_RESEND_SECONDS,
    )
    enforce_rate_limit(
        session,
        action=f"email_code_hourly:{purpose.value}",
        identifier=email,
        limit=EMAIL_CODE_EMAIL_HOURLY_LIMIT,
        window_seconds=EMAIL_CODE_HOURLY_WINDOW_SECONDS,
    )
    enforce_rate_limit(
        session,
        action="email_code_ip_hourly",
        identifier=request_ip,
        limit=EMAIL_CODE_IP_HOURLY_LIMIT,
        window_seconds=EMAIL_CODE_HOURLY_WINDOW_SECONDS,
    )


def find_eligible_user(session: Session, email: str) -> User | None:
    return session.scalar(
        select(User).where(
            User.email == email,
            User.is_active.is_(True),
            User.email_verified_at.is_not(None),
        )
    )


def issue_and_send_code(
    session: Session,
    sender: SmtpEmailSender,
    *,
    email: str,
    purpose: EmailCodePurpose,
    request_ip: str,
) -> None:
    code, email_code = issue_email_code(
        session,
        email=email,
        purpose=purpose,
        request_ip=request_ip,
    )
    email_code_id = email_code.id
    session.commit()
    try:
        sender.send_code(email, code, purpose)
    except EmailDeliveryError as exc:
        session.execute(
            update(EmailCode)
            .where(EmailCode.id == email_code_id)
            .values(consumed_at=datetime.now(UTC))
        )
        session.commit()
        logger.error("验证码邮件发送失败 (%s)", type(exc).__name__)
        raise api_error(503, "EMAIL_DELIVERY_FAILED", "邮件发送失败，请稍后重试") from exc


@router.post(
    "/register/send-code",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=CodeAcceptedResponse,
)
def send_register_code(
    payload: EmailOnlyRequest,
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    email_sender: Annotated[SmtpEmailSender, Depends(get_email_sender)],
) -> CodeAcceptedResponse:
    email = normalize_email(str(payload.email))
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise api_error(409, "EMAIL_ALREADY_REGISTERED", "该邮箱已注册")

    request_ip = client_ip(request)
    check_code_send_limits(
        session, email=email, purpose=EmailCodePurpose.REGISTER, request_ip=request_ip
    )
    issue_and_send_code(
        session,
        email_sender,
        email=email,
        purpose=EmailCodePurpose.REGISTER,
        request_ip=request_ip,
    )
    return CodeAcceptedResponse()


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    email = normalize_email(str(payload.email))
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise api_error(409, "EMAIL_ALREADY_REGISTERED", "该邮箱已注册")

    if not verify_email_code(
        session,
        email=email,
        purpose=EmailCodePurpose.REGISTER,
        code=payload.code,
    ):
        raise api_error(401, "INVALID_CODE", "验证码无效或已过期")

    display_name = payload.display_name or email.partition("@")[0][:50] or "用户"
    user = User(
        email=email,
        password_hash=hash_password(payload.password.get_secret_value()),
        display_name=display_name,
        email_verified_at=datetime.now(UTC),
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "EMAIL_ALREADY_REGISTERED", "该邮箱已注册") from exc

    settings: Settings = request.app.state.settings
    result = UserResponse.model_validate(user)
    token = create_auth_session(session, user, settings.session_ttl_days)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "EMAIL_ALREADY_REGISTERED", "该邮箱已注册") from exc

    set_session_cookie(response, token, settings)
    return result


@router.post(
    "/login/send-code",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=CodeAcceptedResponse,
)
def send_login_code(
    payload: EmailOnlyRequest,
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    email_sender: Annotated[SmtpEmailSender, Depends(get_email_sender)],
) -> CodeAcceptedResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    check_code_send_limits(
        session, email=email, purpose=EmailCodePurpose.LOGIN, request_ip=request_ip
    )
    if find_eligible_user(session, email) is not None:
        issue_and_send_code(
            session,
            email_sender,
            email=email,
            purpose=EmailCodePurpose.LOGIN,
            request_ip=request_ip,
        )
    return CodeAcceptedResponse()


@router.post("/login/code", response_model=UserResponse)
def login_with_code(
    payload: EmailCodeLoginRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    email = normalize_email(str(payload.email))
    user = find_eligible_user(session, email)
    if user is None:
        raise api_error(401, "INVALID_CODE", "验证码无效或已过期")

    if not verify_email_code(
        session,
        email=email,
        purpose=EmailCodePurpose.LOGIN,
        code=payload.code,
    ):
        raise api_error(401, "INVALID_CODE", "验证码无效或已过期")

    settings: Settings = request.app.state.settings
    result = UserResponse.model_validate(user)
    token = create_auth_session(session, user, settings.session_ttl_days)
    session.commit()
    set_session_cookie(response, token, settings)
    return result


@router.post("/login/password", response_model=UserResponse)
def login_with_password(
    payload: PasswordLoginRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    enforce_rate_limit(
        session,
        action="password_login_account",
        identifier=f"{email}|{request_ip}",
        limit=PASSWORD_LOGIN_LIMIT,
        window_seconds=PASSWORD_LOGIN_WINDOW_SECONDS,
    )
    enforce_rate_limit(
        session,
        action="password_login_ip",
        identifier=request_ip,
        limit=PASSWORD_LOGIN_IP_LIMIT,
        window_seconds=PASSWORD_LOGIN_WINDOW_SECONDS,
    )

    user = authenticate_user(
        session,
        email,
        payload.password.get_secret_value(),
    )
    if user is None:
        raise api_error(401, "INVALID_CREDENTIALS", "邮箱或密码错误")

    settings: Settings = request.app.state.settings
    result = UserResponse.model_validate(user)
    token = create_auth_session(session, user, settings.session_ttl_days)
    session.commit()
    set_session_cookie(response, token, settings)
    return result


@router.post(
    "/password/send-code",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=CodeAcceptedResponse,
)
def send_password_reset_code(
    payload: EmailOnlyRequest,
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    email_sender: Annotated[SmtpEmailSender, Depends(get_email_sender)],
) -> CodeAcceptedResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    check_code_send_limits(
        session,
        email=email,
        purpose=EmailCodePurpose.RESET_PASSWORD,
        request_ip=request_ip,
    )
    if find_eligible_user(session, email) is not None:
        issue_and_send_code(
            session,
            email_sender,
            email=email,
            purpose=EmailCodePurpose.RESET_PASSWORD,
            request_ip=request_ip,
        )
    return CodeAcceptedResponse()


@router.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(
    payload: PasswordResetRequest,
    response: Response,
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    email = normalize_email(str(payload.email))
    user = find_eligible_user(session, email)
    if user is None:
        raise api_error(401, "INVALID_CODE", "验证码无效或已过期")

    if not verify_email_code(
        session,
        email=email,
        purpose=EmailCodePurpose.RESET_PASSWORD,
        code=payload.code,
    ):
        raise api_error(401, "INVALID_CODE", "验证码无效或已过期")

    now = datetime.now(UTC)
    user.password_hash = hash_password(payload.new_password.get_secret_value())
    session.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    session.commit()
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    authenticated: Annotated[AuthenticatedSession, Depends(get_current_auth)],
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    authenticated.auth_session.revoked_at = datetime.now(UTC)
    session.commit()
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserResponse)
def current_user(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return UserResponse.model_validate(user)
