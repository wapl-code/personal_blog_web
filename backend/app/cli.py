"""站点管理命令行：账号、清理、配置检查和内容导出。"""

import argparse
import getpass
import os
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from email.errors import MessageError
from email.headerregistry import Address
from pathlib import Path

from email_validator import EmailNotValidError, validate_email
from pydantic import ValidationError
from sqlalchemy import Engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import describe_exception
from app.core.security import hash_password, normalize_email
from app.db.session import create_db_engine
from app.models import User
from app.schemas.auth import MAX_DISPLAY_NAME_LENGTH, clean_display_name
from app.services.content_export import (
    ExportTargetExists,
    ExportTargetInvalid,
    export_content,
)
from app.services.maintenance import purge_expired
from app.services.media_maintenance import clean_media
from app.services.users import LastActiveAdmin, UserNotFound, set_user_active

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="wapl 的小站管理命令",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    create = commands.add_parser("create-admin", help="创建管理员账号")
    create.add_argument("--email", required=True, help="管理员邮箱")
    create.add_argument("--name", help="显示名称，默认使用“管理员”")
    create.add_argument("--password", help="密码；不传时交互输入")

    promote = commands.add_parser("promote-admin", help="将已有账号提升为管理员")
    promote.add_argument("--email", required=True, help="已有账号邮箱")

    disable = commands.add_parser("disable-user", help="停用账号，并使其所有登录失效")
    disable.add_argument("--email", required=True, help="已有账号邮箱")

    enable = commands.add_parser("enable-user", help="重新启用账号")
    enable.add_argument("--email", required=True, help="已有账号邮箱")

    commands.add_parser("cleanup", help="清理过期的登录会话、验证码和限流记录")
    commands.add_parser("check-config", help="检查配置，不显示配置的值")

    media = commands.add_parser(
        "clean-media", help="去掉旧图片的拍摄信息并清理缩略图，默认只检查"
    )
    media.add_argument("--apply", action="store_true", help="实际写入；请先备份")

    export = commands.add_parser("export-content", help="导出文章、项目、动态和图片")
    export.add_argument("--output", required=True, type=Path, help="压缩包路径，.zip 结尾")
    export.add_argument(
        "--include-guestbook", action="store_true", help="同时导出留言（不含邮箱）"
    )
    export.add_argument("--force", action="store_true", help="覆盖已有文件")
    return parser


def parse_email(value: str) -> str:
    try:
        result = validate_email(value.strip(), check_deliverability=False)
    except EmailNotValidError as exc:
        raise ValueError("邮箱格式不正确") from exc
    return normalize_email(result.normalized)


def read_password(provided: str | None) -> str:
    if provided is None:
        first = getpass.getpass("密码（至少 8 位）: ")
        second = getpass.getpass("再次输入密码: ")
        if first != second:
            raise ValueError("两次输入的密码不一致")
        password = first
    else:
        password = provided
    if not 8 <= len(password) <= 128:
        raise ValueError("密码长度需要在 8 到 128 位之间")
    return password


def create_admin(engine: Engine, _settings: Settings, args: argparse.Namespace) -> int:
    with Session(engine) as session:
        if session.scalar(select(User.id).where(User.email == args.email)) is not None:
            print(f"{args.email} 已存在，可使用 promote-admin 提升管理员。")
            return 1

        try:
            password = read_password(args.password)
        except ValueError as exc:
            print(f"错误：{exc}")
            return 2

        display_name = clean_display_name(args.name or "") or "管理员"
        if len(display_name) > MAX_DISPLAY_NAME_LENGTH:
            print(f"错误：显示名称不能超过 {MAX_DISPLAY_NAME_LENGTH} 个字符")
            return 2

        session.add(
            User(
                email=args.email,
                password_hash=hash_password(password),
                display_name=display_name,
                role="admin",
                email_verified_at=datetime.now(UTC),
            )
        )
        session.commit()
    print(f"管理员账号已创建：{args.email}")
    return 0


def promote_admin(engine: Engine, _settings: Settings, args: argparse.Namespace) -> int:
    with Session(engine) as session:
        user = session.scalar(select(User).where(User.email == args.email))
        if user is None:
            print(f"找不到账号：{args.email}")
            return 1
        if user.role == "admin" and user.is_active:
            print(f"{args.email} 已经是管理员。")
            return 0
        if user.role == "admin":
            print(f"{args.email} 已经是管理员，但账号已停用，可使用 enable-user 启用。")
            return 1
        user.role = "admin"
        user.is_active = True
        if user.email_verified_at is None:
            user.email_verified_at = datetime.now(UTC)
        session.commit()
    print(f"已将 {args.email} 提升为管理员。")
    return 0


def change_user_status(engine: Engine, _settings: Settings, args: argparse.Namespace) -> int:
    active = args.command == "enable-user"
    with Session(engine) as session:
        try:
            changed = set_user_active(session, args.email, active=active)
        except UserNotFound:
            print(f"找不到账号：{args.email}")
            return 1
        except LastActiveAdmin:
            print("错误：这是最后一个可用的管理员，不能停用。")
            return 1
    if active:
        print(f"已启用 {args.email}。" if changed else f"{args.email} 本来就是启用状态。")
    elif changed:
        print(f"已停用 {args.email}，现有登录已全部失效。")
    else:
        print(f"{args.email} 本来就是停用状态。")
    return 0


def cleanup(engine: Engine, _settings: Settings, _args: argparse.Namespace) -> int:
    with Session(engine) as session:
        result = purge_expired(session)
    print(
        f"已清理：登录会话 {result.sessions} 条，"
        f"验证码 {result.email_codes} 条，限流记录 {result.rate_limits} 条。"
    )
    return 0


def run_clean_media(engine: Engine, settings: Settings, args: argparse.Namespace) -> int:
    with Session(engine) as session:
        report = clean_media(session, settings, apply=args.apply)
    for message in report.messages:
        print(f"- {message}")
    action = "已清理" if args.apply else "需要清理"
    print(
        f"共检查 {report.checked} 张图片：{action} {report.cleaned} 张，"
        f"无需处理 {report.unchanged} 张，失败 {report.failed} 张；"
        f"缩略图缓存{action} {report.cache_files} 个，无记录的文件 {report.orphan_files} 个。"
    )
    if not args.apply and (report.cleaned or report.cache_files):
        print("目前只做了检查。备份后加上 --apply 才会写入。")
    return 1 if report.failed else 0


def run_export(engine: Engine, settings: Settings, args: argparse.Namespace) -> int:
    try:
        report = export_content(
            engine,
            settings,
            args.output,
            include_guestbook=args.include_guestbook,
            force=args.force,
        )
    except ExportTargetExists:
        print("错误：输出文件已存在，加上 --force 才会覆盖。")
        return 2
    except ExportTargetInvalid as exc:
        print(f"错误：{exc}")
        return 2
    except OSError as exc:
        print(f"写入导出文件失败：{type(exc).__name__}")
        return 1

    counts = report.counts
    summary = (
        f"文章 {counts['posts']} 篇，项目 {counts['projects']} 个，"
        f"动态 {counts['moments']} 条，图片 {counts['media']} 张"
    )
    if "guestbook" in counts:
        summary += f"，留言 {counts['guestbook']} 条"
    print(f"已导出到 {args.output}：{summary}。包含草稿，请妥善保管。")
    if args.output.resolve().is_relative_to(PROJECT_ROOT):
        print("注意：导出文件在项目目录内，不要提交到 Git。")
    if report.unresolved_links:
        print(f"有 {len(report.unresolved_links)} 处引用的图片已不存在，清单见 manifest.json。")
    if report.missing_media:
        print(f"缺少 {len(report.missing_media)} 个图片文件，清单见 manifest.json：")
        for path in report.missing_media:
            print(f"- {path}")
        return 1
    return 0


def _load_settings() -> Settings | None:
    """读取失败时只说明是哪一项，不显示填写的内容。"""
    try:
        return Settings()
    except ValidationError as exc:
        print("配置有误：")
        for error in exc.errors(include_input=False, include_url=False):
            name = ".".join(str(part) for part in error["loc"]).upper()
            if error["type"] == "missing":
                problem = "没有填写"
            else:
                problem = f"格式或范围不正确（{error['type']}）"
            print(f"- {name}：{problem}")
    except OSError as exc:
        print(f"无法读取 backend/.env（{type(exc).__name__}），请检查文件所有者和权限。")
    except UnicodeDecodeError:
        print("backend/.env 不是 UTF-8 编码。")
    return None


def _configuration_errors(settings: Settings) -> list[str]:
    errors: list[str] = []
    database_url = settings.database_url.get_secret_value()
    try:
        url = make_url(database_url)
    except (ArgumentError, ValueError):
        errors.append("DATABASE_URL 格式不正确，密码中的特殊字符需要 URL 编码")
    else:
        if url.drivername != "postgresql+psycopg":
            errors.append("DATABASE_URL 需要以 postgresql+psycopg:// 开头")
        if not url.database:
            errors.append("DATABASE_URL 没有写数据库名")
        if "CHANGE_ME" in database_url:
            errors.append("DATABASE_URL 仍是示例密码")
    if (
        settings.smtp_password is not None
        and settings.smtp_password.get_secret_value() == "CHANGE_ME"
    ):
        errors.append("SMTP_PASSWORD 仍是示例值")
    try:
        sender = Address(addr_spec=settings.smtp_from_email)
        valid_sender = bool(sender.username and sender.domain)
    except (ValueError, MessageError):
        valid_sender = False
    if not valid_sender:
        errors.append("SMTP_FROM_EMAIL 不是有效的邮箱地址")

    # 目录可以由程序自动创建，此时检查最近的上级目录。
    directory = settings.upload_dir.absolute()
    while not directory.exists() and directory != directory.parent:
        directory = directory.parent
    if not directory.is_dir() or not os.access(directory, os.W_OK):
        errors.append("UPLOAD_DIR 不是目录，或当前用户没有写入权限")
    return errors


def check_config() -> int:
    settings = _load_settings()
    if settings is None:
        return 1
    errors = _configuration_errors(settings)
    for message in errors:
        print(f"错误：{message}")
    for message in settings.configuration_warnings():
        print(f"提醒：{message}")
    if errors:
        return 1
    print("配置检查通过。")
    return 0


COMMANDS: dict[str, Callable[[Engine, Settings, argparse.Namespace], int]] = {
    "create-admin": create_admin,
    "promote-admin": promote_admin,
    "disable-user": change_user_status,
    "enable-user": change_user_status,
    "cleanup": cleanup,
    "clean-media": run_clean_media,
    "export-content": run_export,
}


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check-config":
        return check_config()
    if hasattr(args, "email"):
        try:
            args.email = parse_email(args.email)
        except ValueError as exc:
            print(f"错误：{exc}")
            return 2

    settings = _load_settings()
    if settings is None:
        return 1
    try:
        engine = create_db_engine(settings)
    except (ArgumentError, ValueError, ImportError):
        # 少写 +psycopg 时会去找没有安装的驱动。原始错误可能带有连接信息，不直接显示。
        print("错误：DATABASE_URL 格式不正确，可用 check-config 检查。")
        return 1
    try:
        return COMMANDS[args.command](engine, settings, args)
    except SQLAlchemyError as exc:
        print(f"数据库操作失败：{describe_exception(exc)}")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
