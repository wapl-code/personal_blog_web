import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status
from sqlalchemy import Engine, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_auth,
    get_current_user,
    get_email_sender,
    get_settings,
    verify_request_source,
)
from app.api.rate_limits import client_ip, enforce_rate_limit
from app.core.config import Settings
from app.core.errors import api_error
from app.core.security import SESSION_COOKIE_NAME, hash_password, normalize_email
from app.db.session import SessionDep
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
    default_display_name,
)
from app.services.email import EmailDeliveryError, SmtpEmailSender
from app.services.email_codes import (
    EmailCodePurpose,
    issue_email_code,
    verify_email_code,
)
from app.services.maintenance import purge_expired
from app.services.rate_limit import release_rate_limit

logger = logging.getLogger(__name__)

EMAIL_CODE_RESEND_SECONDS = 60
# 同一 IP 对同一邮箱的上限较严，邮箱总上限较宽，只用来防止邮件轰炸。
EMAIL_CODE_SOURCE_HOURLY_LIMIT = 5
EMAIL_CODE_EMAIL_HOURLY_LIMIT = 20
EMAIL_CODE_IP_HOURLY_LIMIT = 30
EMAIL_CODE_HOURLY_WINDOW_SECONDS = 60 * 60
REGISTER_CHECK_IP_LIMIT = 40
CODE_VERIFY_IP_LIMIT = 60
CODE_VERIFY_IP_WINDOW_SECONDS = 60 * 60
CODE_FAILURE_SOURCE_DAILY_LIMIT = 10
CODE_FAILURE_EMAIL_DAILY_LIMIT = 40
CODE_FAILURE_WINDOW_SECONDS = 24 * 60 * 60
PASSWORD_LOGIN_LIMIT = 10
PASSWORD_LOGIN_IP_LIMIT = 30
PASSWORD_LOGIN_WINDOW_SECONDS = 15 * 60
PURGE_LOGIN_INTERVAL = 50

router = APIRouter(
    prefix="/auth",
    tags=["认证"],
    dependencies=[Depends(verify_request_source)],
)


@dataclass(frozen=True, slots=True)
class RateLimit:
    action: str
    identifier: str
    limit: int
    window_seconds: int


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


def require_registration_open(
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    if not settings.registration_enabled:
        raise api_error(403, "REGISTRATION_CLOSED", "暂不开放新用户注册")


def _code_send_counters(
    email: str, purpose: EmailCodePurpose, request_ip: str
) -> list[RateLimit]:
    """单个 IP 只能用掉自己的份额，不能让邮箱主人收不到验证码。"""
    source = f"{email}|{request_ip}"
    return [
        RateLimit(
            f"email_code_cooldown:{purpose.value}", source, 1, EMAIL_CODE_RESEND_SECONDS
        ),
        RateLimit(
            f"email_code_hourly:{purpose.value}",
            source,
            EMAIL_CODE_SOURCE_HOURLY_LIMIT,
            EMAIL_CODE_HOURLY_WINDOW_SECONDS,
        ),
        RateLimit(
            f"email_code_total:{purpose.value}",
            email,
            EMAIL_CODE_EMAIL_HOURLY_LIMIT,
            EMAIL_CODE_HOURLY_WINDOW_SECONDS,
        ),
    ]


def _code_attempt_counters(
    email: str, purpose: EmailCodePurpose, request_ip: str
) -> list[RateLimit]:
    """按天累计输错次数，重新发送验证码不会清零。"""
    return [
        RateLimit(
            f"email_code_failures:{purpose.value}",
            f"{email}|{request_ip}",
            CODE_FAILURE_SOURCE_DAILY_LIMIT,
            CODE_FAILURE_WINDOW_SECONDS,
        ),
        RateLimit(
            f"email_code_failures_total:{purpose.value}",
            email,
            CODE_FAILURE_EMAIL_DAILY_LIMIT,
            CODE_FAILURE_WINDOW_SECONDS,
        ),
    ]


def enforce_limits(session: Session, counters: list[RateLimit]) -> None:
    for counter in counters:
        enforce_rate_limit(
            session,
            action=counter.action,
            identifier=counter.identifier,
            limit=counter.limit,
            window_seconds=counter.window_seconds,
        )


def release_limits(session: Session, counters: list[RateLimit]) -> None:
    for counter in counters:
        release_rate_limit(
            session, action=counter.action, identifier=counter.identifier
        )


def check_code_send_limits(
    session: Session,
    *,
    email: str,
    purpose: EmailCodePurpose,
    request_ip: str,
) -> None:
    # 先检查 IP：已被限流的来源不能继续占用邮箱的次数，也不会新增记录。
    enforce_rate_limit(
        session,
        action="email_code_ip_hourly",
        identifier=request_ip,
        limit=EMAIL_CODE_IP_HOURLY_LIMIT,
        window_seconds=EMAIL_CODE_HOURLY_WINDOW_SECONDS,
    )
    enforce_limits(session, _code_send_counters(email, purpose, request_ip))


def check_code_verify_ip_limit(session: Session, request_ip: str) -> None:
    enforce_rate_limit(
        session,
        action="email_code_verify_ip",
        identifier=request_ip,
        limit=CODE_VERIFY_IP_LIMIT,
        window_seconds=CODE_VERIFY_IP_WINDOW_SECONDS,
    )


def require_valid_code(
    session: Session,
    *,
    email: str,
    purpose: EmailCodePurpose,
    code: str,
    request_ip: str,
) -> None:
    counters = _code_attempt_counters(email, purpose, request_ip)
    # 先占用次数再校验，并发请求也无法超出上限；校验通过后退回。
    enforce_limits(session, counters)
    if not verify_email_code(session, email=email, purpose=purpose, code=code):
        raise api_error(401, "INVALID_CODE", "验证码无效或已过期")
    release_limits(session, counters)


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
        logger.error("验证码邮件发送失败 (%s)", exc)
        raise


def send_code_to_existing_user(
    engine: Engine,
    sender: SmtpEmailSender,
    *,
    email: str,
    purpose: EmailCodePurpose,
    request_ip: str,
) -> None:
    """在响应之后执行，响应内容和耗时都不会透露邮箱是否注册。"""
    try:
        with Session(engine) as session:
            if find_eligible_user(session, email) is None:
                return
            issue_and_send_code(
                session,
                sender,
                email=email,
                purpose=purpose,
                request_ip=request_ip,
            )
    except EmailDeliveryError:
        # 失败已记录日志。次数不退回：未注册的邮箱不会退回，
        # 两者不一致时，多试几次就能看出邮箱是否注册。
        return
    except SQLAlchemyError as exc:
        logger.error("发送验证码时数据库操作失败", exc_info=exc)


def purge_after_login(engine: Engine) -> None:
    try:
        with Session(engine) as session:
            purge_expired(session)
    except SQLAlchemyError as exc:
        logger.warning("清理过期登录数据失败", exc_info=exc)


def log_in(
    session: Session,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    user: User,
) -> UserResponse:
    settings: Settings = request.app.state.settings
    result = UserResponse.model_validate(user)
    token = create_auth_session(session, user, settings.session_ttl_days)
    session.commit()
    set_session_cookie(response, token, settings)
    # 没有配置定时任务时，偶尔顺带清理一次过期数据。
    if secrets.randbelow(PURGE_LOGIN_INTERVAL) == 0:
        background_tasks.add_task(purge_after_login, request.app.state.engine)
    return result


@router.post(
    "/register/send-code",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=CodeAcceptedResponse,
    dependencies=[Depends(require_registration_open)],
)
def send_register_code(
    payload: EmailOnlyRequest,
    request: Request,
    session: SessionDep,
    email_sender: Annotated[SmtpEmailSender, Depends(get_email_sender)],
) -> CodeAcceptedResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    # 注册会提示邮箱是否已存在，因此用单独的 IP 计数限制查询次数。
    enforce_rate_limit(
        session,
        action="register_check_ip",
        identifier=request_ip,
        limit=REGISTER_CHECK_IP_LIMIT,
        window_seconds=EMAIL_CODE_HOURLY_WINDOW_SECONDS,
    )
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise api_error(409, "EMAIL_ALREADY_REGISTERED", "该邮箱已注册")

    check_code_send_limits(
        session, email=email, purpose=EmailCodePurpose.REGISTER, request_ip=request_ip
    )
    try:
        issue_and_send_code(
            session,
            email_sender,
            email=email,
            purpose=EmailCodePurpose.REGISTER,
            request_ip=request_ip,
        )
    except EmailDeliveryError as exc:
        # 邮件没有发出，退回这个邮箱的次数，可以马上重试。
        # IP 次数保留，避免故障期间被反复请求。
        release_limits(
            session, _code_send_counters(email, EmailCodePurpose.REGISTER, request_ip)
        )
        session.commit()
        raise api_error(503, "EMAIL_DELIVERY_FAILED", "邮件发送失败，请稍后重试") from exc
    return CodeAcceptedResponse()


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse,
    dependencies=[Depends(require_registration_open)],
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    background_tasks: BackgroundTasks,
) -> UserResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    check_code_verify_ip_limit(session, request_ip)
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise api_error(409, "EMAIL_ALREADY_REGISTERED", "该邮箱已注册")

    require_valid_code(
        session,
        email=email,
        purpose=EmailCodePurpose.REGISTER,
        code=payload.code,
        request_ip=request_ip,
    )
    user = User(
        email=email,
        password_hash=hash_password(payload.password.get_secret_value()),
        display_name=payload.display_name or default_display_name(),
        email_verified_at=datetime.now(UTC),
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "EMAIL_ALREADY_REGISTERED", "该邮箱已注册") from exc

    return log_in(session, request, response, background_tasks, user)


@router.post(
    "/login/send-code",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=CodeAcceptedResponse,
)
def send_login_code(
    payload: EmailOnlyRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    session: SessionDep,
    email_sender: Annotated[SmtpEmailSender, Depends(get_email_sender)],
) -> CodeAcceptedResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    check_code_send_limits(
        session, email=email, purpose=EmailCodePurpose.LOGIN, request_ip=request_ip
    )
    background_tasks.add_task(
        send_code_to_existing_user,
        request.app.state.engine,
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
    background_tasks: BackgroundTasks,
    session: SessionDep,
) -> UserResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    check_code_verify_ip_limit(session, request_ip)
    require_valid_code(
        session,
        email=email,
        purpose=EmailCodePurpose.LOGIN,
        code=payload.code,
        request_ip=request_ip,
    )
    # 验证码只发给可登录的账号；这里防止账号在发送之后被停用。
    user = find_eligible_user(session, email)
    if user is None:
        raise api_error(401, "INVALID_CODE", "验证码无效或已过期")

    return log_in(session, request, response, background_tasks, user)


@router.post("/login/password", response_model=UserResponse)
def login_with_password(
    payload: PasswordLoginRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    session: SessionDep,
) -> UserResponse:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    # 先检查 IP，已被限流的来源换邮箱重试时不会新增记录。
    enforce_rate_limit(
        session,
        action="password_login_ip",
        identifier=request_ip,
        limit=PASSWORD_LOGIN_IP_LIMIT,
        window_seconds=PASSWORD_LOGIN_WINDOW_SECONDS,
    )
    enforce_rate_limit(
        session,
        action="password_login_account",
        identifier=f"{email}|{request_ip}",
        limit=PASSWORD_LOGIN_LIMIT,
        window_seconds=PASSWORD_LOGIN_WINDOW_SECONDS,
    )

    user = authenticate_user(
        session,
        email,
        payload.password.get_secret_value(),
    )
    if user is None:
        raise api_error(401, "INVALID_CREDENTIALS", "邮箱或密码错误")

    return log_in(session, request, response, background_tasks, user)


@router.post(
    "/password/send-code",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=CodeAcceptedResponse,
)
def send_password_reset_code(
    payload: EmailOnlyRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    session: SessionDep,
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
    background_tasks.add_task(
        send_code_to_existing_user,
        request.app.state.engine,
        email_sender,
        email=email,
        purpose=EmailCodePurpose.RESET_PASSWORD,
        request_ip=request_ip,
    )
    return CodeAcceptedResponse()


@router.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(
    payload: PasswordResetRequest,
    request: Request,
    response: Response,
    session: SessionDep,
) -> Response:
    email = normalize_email(str(payload.email))
    request_ip = client_ip(request)
    check_code_verify_ip_limit(session, request_ip)
    require_valid_code(
        session,
        email=email,
        purpose=EmailCodePurpose.RESET_PASSWORD,
        code=payload.code,
        request_ip=request_ip,
    )
    user = find_eligible_user(session, email)
    if user is None:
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
    session: SessionDep,
) -> Response:
    authenticated.auth_session.revoked_at = datetime.now(UTC)
    session.commit()
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserResponse)
def current_user(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return UserResponse.model_validate(user)
