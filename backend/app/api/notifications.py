"""给站长的邮件提醒。"""

import logging

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import GuestbookMessage
from app.services.email import EmailDeliveryError, SmtpEmailSender
from app.services.guestbook import to_message_summary
from app.services.rate_limit import consume_rate_limit

logger = logging.getLogger(__name__)

# 全站合计每小时最多几封，留言再多也不会刷满邮箱；后台仍能看到全部留言。
NOTIFY_LIMIT = 6
NOTIFY_WINDOW_SECONDS = 3600


def notify_new_message(
    background: BackgroundTasks,
    session: Session,
    settings: Settings,
    sender: SmtpEmailSender,
    message: GuestbookMessage,
) -> None:
    """响应发出后再发信，邮件服务变慢或出错都不影响留言。"""
    recipient = settings.guestbook_notify_email
    if not recipient or message.user.role == "admin":
        return
    author = to_message_summary(message).author_name
    content = message.content
    retry_after = consume_rate_limit(
        session,
        action="guestbook_notify",
        identifier="all",
        limit=NOTIFY_LIMIT,
        window_seconds=NOTIFY_WINDOW_SECONDS,
    )
    session.commit()
    if not retry_after:
        background.add_task(_send, sender, recipient, author, content)


def _send(sender: SmtpEmailSender, recipient: str, author: str, content: str) -> None:
    try:
        sender.send_guestbook_notice(recipient, author, content)
    except EmailDeliveryError as exc:
        logger.warning("留言提醒邮件发送失败：%s", exc)
