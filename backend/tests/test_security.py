import uuid

import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_token,
    new_csrf_token,
    new_refresh_token,
)


def test_access_token_round_trip():
    user_id = uuid.uuid4()
    token, expires_in = create_access_token(user_id, "contributor")
    payload = decode_access_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["role"] == "contributor"
    assert expires_in > 0


def test_refresh_tokens_are_random_and_hashable():
    first = new_refresh_token()
    second = new_refresh_token()
    assert first != second
    assert len(hash_token(first)) == 64
    assert len(new_csrf_token()) >= 32


def test_rejects_invalid_access_token():
    with pytest.raises(ValueError):
        decode_access_token("not-a-token")
