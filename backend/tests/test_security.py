import uuid

import pytest
from jose import JWTError

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password_roundtrip():
    hashed = hash_password("correct-password")
    assert verify_password("correct-password", hashed)


def test_verify_password_rejects_wrong_password():
    hashed = hash_password("correct-password")
    assert not verify_password("wrong-password", hashed)


def test_access_token_roundtrip():
    user_id = uuid.uuid4()
    token = create_access_token(user_id)
    assert decode_token(token, expected_type="access") == user_id


def test_refresh_token_roundtrip():
    user_id = uuid.uuid4()
    token = create_refresh_token(user_id)
    assert decode_token(token, expected_type="refresh") == user_id


def test_access_token_rejected_when_expecting_refresh():
    token = create_access_token(uuid.uuid4())
    with pytest.raises(JWTError):
        decode_token(token, expected_type="refresh")


def test_refresh_token_rejected_when_expecting_access():
    token = create_refresh_token(uuid.uuid4())
    with pytest.raises(JWTError):
        decode_token(token, expected_type="access")


def test_garbage_token_raises():
    with pytest.raises(JWTError):
        decode_token("not-a-real-token", expected_type="access")
