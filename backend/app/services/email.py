import smtplib
import ssl
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from app.core.config import Settings
from app.services.email_codes import EMAIL_CODE_TTL_MINUTES, EmailCodePurpose

_PURPOSE_TEXT = {
    EmailCodePurpose.REGISTER: ("注册验证码", "注册账号"),
    EmailCodePurpose.LOGIN: ("登录验证码", "登录"),
    EmailCodePurpose.RESET_PASSWORD: ("重设密码验证码", "重设密码"),
}


# 提醒邮件里最多引用这么多字，完整内容在后台看。
_EXCERPT_LENGTH = 300


class EmailDeliveryError(Exception):
    """说明文字会写进日志，不能包含收件人地址。"""


def _failure_reason(exc: Exception) -> str:
    # 服务器返回的原文可能带有收件人地址，只保留类型和状态码。
    name = type(exc).__name__
    if isinstance(exc, smtplib.SMTPResponseException):
        return f"{name} {exc.smtp_code}"
    return name


class SmtpEmailSender:
    def __init__(self, settings: Settings):
        self.settings = settings

    def send_code(self, email: str, code: str, purpose: EmailCodePurpose) -> None:
        subject_label, action = _PURPOSE_TEXT[purpose]
        self._send_text(
            email,
            subject_label,
            "你好，\n\n"
            f"你正在{action}，验证码是：\n\n"
            f"    {code}\n\n"
            f"验证码 {EMAIL_CODE_TTL_MINUTES} 分钟内有效，只能使用一次。\n"
            "如果不是你本人操作，请忽略这封邮件，不要将验证码告诉他人。\n\n"
            "— wapl 的小站\n",
        )

    def send_guestbook_notice(self, email: str, author: str, content: str) -> None:
        """提醒站长有新留言待审核。"""
        excerpt = content[:_EXCERPT_LENGTH]
        if len(content) > _EXCERPT_LENGTH:
            excerpt += "……"
        # 昵称由访客填写，只放在正文里，不进邮件标题。
        self._send_text(
            email,
            "有新留言待审核",
            f"{author} 留言：\n\n{excerpt}\n\n"
            "到后台的“留言”里审核或回复。\n\n"
            "— wapl 的小站\n",
        )

    def _send_text(self, email: str, subject: str, text: str) -> None:
        message = EmailMessage()
        message["From"] = Address(
            display_name=self.settings.smtp_from_name,
            addr_spec=self.settings.smtp_from_email,
        )
        message["To"] = email
        message["Subject"] = f"{subject} · wapl 的小站"
        message["Date"] = formatdate(localtime=True)
        message["Message-ID"] = make_msgid(domain=self._from_domain())
        message.set_content(text)
        self._send(message)

    def _from_domain(self) -> str:
        return self.settings.smtp_from_email.rpartition("@")[2] or "localhost"

    def _send(self, message: EmailMessage) -> None:
        settings = self.settings
        if settings.smtp_ssl and settings.smtp_starttls:
            raise EmailDeliveryError("SMTP_SSL 与 SMTP_STARTTLS 不能同时启用")

        try:
            if settings.smtp_ssl:
                with smtplib.SMTP_SSL(
                    settings.smtp_host,
                    settings.smtp_port,
                    timeout=settings.smtp_timeout_seconds,
                    context=ssl.create_default_context(),
                ) as smtp:
                    self._authenticate(smtp)
                    smtp.send_message(message)
                return

            with smtplib.SMTP(
                settings.smtp_host,
                settings.smtp_port,
                timeout=settings.smtp_timeout_seconds,
            ) as smtp:
                if settings.smtp_starttls:
                    smtp.starttls(context=ssl.create_default_context())
                    smtp.ehlo()
                self._authenticate(smtp)
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            raise EmailDeliveryError(_failure_reason(exc)) from exc

    def _authenticate(self, smtp: smtplib.SMTP) -> None:
        settings = self.settings
        if not settings.smtp_username:
            return

        password = (
            settings.smtp_password.get_secret_value()
            if settings.smtp_password is not None
            else ""
        )
        smtp.login(settings.smtp_username, password)
