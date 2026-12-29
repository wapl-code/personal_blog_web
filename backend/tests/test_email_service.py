import smtplib

import pytest

from app.core.config import Settings
from app.services.email import EmailDeliveryError, SmtpEmailSender
from app.services.email_codes import EmailCodePurpose, generate_email_code


class FakeSMTP:
    instances: list["FakeSMTP"] = []

    def __init__(self, host, port, timeout=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.started_tls = False
        self.logged_in = None
        self.message = None
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def starttls(self, context=None):
        self.started_tls = True

    def ehlo(self):
        return None

    def login(self, username, password):
        self.logged_in = (username, password)

    def send_message(self, message):
        self.message = message


def smtp_settings(**overrides):
    values = {
        "database_url": "postgresql+psycopg://localhost/unused",
        "smtp_host": "smtp.test",
        "smtp_port": 2525,
        "smtp_from_email": "no-reply@example.com",
        "smtp_from_name": "wapl 的小站",
        "smtp_timeout_seconds": 3,
    }
    values.update(overrides)
    return Settings(**values)


def test_email_code_is_six_digits():
    code = generate_email_code()
    assert len(code) == 6
    assert code.isdigit()


def test_smtp_sender_sends_code_with_configured_connection(monkeypatch):
    FakeSMTP.instances.clear()
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    sender = SmtpEmailSender(
        smtp_settings(
            smtp_username="smtp-user",
            smtp_password="smtp-password",
            smtp_starttls=True,
        )
    )

    sender.send_code("user@example.com", "123456", EmailCodePurpose.LOGIN)

    smtp = FakeSMTP.instances[0]
    assert (smtp.host, smtp.port, smtp.timeout) == ("smtp.test", 2525, 3)
    assert smtp.started_tls
    assert smtp.logged_in == ("smtp-user", "smtp-password")
    assert smtp.message["To"] == "user@example.com"
    assert "登录验证码" in str(smtp.message["Subject"])
    body = smtp.message.get_content()
    assert "123456" in body
    assert "10 分钟" in body


def test_smtp_sender_wraps_delivery_failures(monkeypatch):
    class FailingSMTP(FakeSMTP):
        def send_message(self, message):
            raise smtplib.SMTPException("smtp unavailable")

    monkeypatch.setattr(smtplib, "SMTP", FailingSMTP)
    sender = SmtpEmailSender(smtp_settings())

    with pytest.raises(EmailDeliveryError):
        sender.send_code("user@example.com", "123456", EmailCodePurpose.REGISTER)


def test_delivery_failure_reason_does_not_contain_the_recipient(monkeypatch):
    class RefusingSMTP(FakeSMTP):
        def send_message(self, message):
            raise smtplib.SMTPDataError(550, b"user@example.com does not exist")

    monkeypatch.setattr(smtplib, "SMTP", RefusingSMTP)
    sender = SmtpEmailSender(smtp_settings())

    with pytest.raises(EmailDeliveryError) as caught:
        sender.send_code("user@example.com", "123456", EmailCodePurpose.LOGIN)
    assert str(caught.value) == "SMTPDataError 550"
