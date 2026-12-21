"""账号管理命令行。"""

import argparse
import getpass
from datetime import UTC, datetime
from typing import Sequence

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password, normalize_email
from app.db.session import create_db_engine
from app.models import User


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="wapl 的小站账号管理",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    create = commands.add_parser("create-admin", help="创建管理员账号")
    create.add_argument("--email", required=True, help="管理员邮箱")
    create.add_argument("--name", help="显示名称，默认使用邮箱前缀")
    create.add_argument("--password", help="密码；不传时交互输入")

    promote = commands.add_parser("promote-admin", help="将已有账号提升为管理员")
    promote.add_argument("--email", required=True, help="已有账号邮箱")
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


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        email = parse_email(args.email)
    except ValueError as exc:
        print(f"错误：{exc}")
        return 2

    engine = create_db_engine(Settings())
    try:
        with Session(engine) as session:
            user = session.scalar(select(User).where(User.email == email))

            if args.command == "promote-admin":
                if user is None:
                    print(f"找不到账号：{email}")
                    return 1
                if user.role == "admin":
                    print(f"{email} 已经是管理员。")
                    return 0
                user.role = "admin"
                user.is_active = True
                if user.email_verified_at is None:
                    user.email_verified_at = datetime.now(UTC)
                session.commit()
                print(f"已将 {email} 提升为管理员。")
                return 0

            if user is not None:
                print(f"{email} 已存在，可使用 promote-admin 提升管理员。")
                return 1

            try:
                password = read_password(args.password)
            except ValueError as exc:
                print(f"错误：{exc}")
                return 2

            display_name = (args.name or "").strip()
            if not display_name:
                display_name = email.split("@", 1)[0][:50] or "管理员"
            if len(display_name) > 50:
                print("错误：显示名称不能超过 50 个字符")
                return 2

            session.add(
                User(
                    email=email,
                    password_hash=hash_password(password),
                    display_name=display_name,
                    role="admin",
                    email_verified_at=datetime.now(UTC),
                )
            )
            session.commit()
            print(f"管理员账号已创建：{email}")
            return 0
    except SQLAlchemyError as exc:
        print(f"数据库操作失败：{type(exc).__name__}")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
