import pytest

from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    normalize_email,
    verify_dummy_password,
    verify_password,
)
from app.schemas.auth import clean_display_name
from app.services.auth import default_display_name


def test_passwords_use_argon2id_and_verify_correctly():
    password = "correct horse battery staple"
    password_hash = hash_password(password)

    assert password_hash != password
    assert password_hash.startswith("$argon2id$")
    assert verify_password(password, password_hash)
    assert not verify_password("wrong password", password_hash)
    assert not verify_password(password, "not-a-valid-hash")


def test_session_tokens_are_random_and_only_their_hash_is_derived():
    first = generate_session_token()
    second = generate_session_token()

    assert first != second
    assert hash_session_token(first) == hash_session_token(first)
    assert hash_session_token(first) != first
    assert len(hash_session_token(first)) == 64
    assert normalize_email("  User@Example.COM ") == "user@example.com"


def test_dummy_verification_accepts_any_password():
    assert verify_dummy_password("anything") is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("  新昵称  ", "新昵称"),
        ("wapl\u202e", "wapl"),
        ("wa\u200bpl\u2060", "wapl"),
        ("two\n\tlines\x00", "two lines"),
        ("\ud800name", "name"),
        ("\u3164\u200f ", ""),
        ("程序员 \U0001f468\u200d\U0001f4bb", "程序员 \U0001f468\u200d\U0001f4bb"),
        ("a\u200db", "ab"),
        # 变体选择符等字符看不见，但不属于控制或格式类别。
        ("\ufe0f", ""),
        ("\u034f\u17b4\u180b\ufe00\U000e0100", ""),
        ("Admin\ufe0f", "Admin"),
        ("Ad\u034fmin", "Admin"),
        ("\u2800\ufe0f\u200d", ""),
        ("\u2764\ufe0f\ufe0f", "\u2764\ufe0f"),
        ("1\ufe0f\u20e3 楼", "1\ufe0f\u20e3 楼"),
        (
            "\U0001f3f3\ufe0f\u200d\U0001f308",
            "\U0001f3f3\ufe0f\u200d\U0001f308",
        ),
        ("a \u200b b", "a b"),
    ],
)
def test_display_names_drop_invisible_characters(value, expected):
    assert clean_display_name(value) == expected


def test_default_display_name_is_neutral_and_varies():
    first = default_display_name()
    assert first.startswith("访客")
    assert first != default_display_name()
