from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    normalize_email,
    verify_password,
)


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
