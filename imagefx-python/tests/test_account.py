import pytest
import requests_mock
from datetime import datetime, timedelta, timezone
import sys
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.account import Account, AccountError

@pytest.fixture
def mock_session_response():
    """Fixture to mock the session response from Google Labs API."""
    return {
        "access_token": "test-token",
        "expires": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat().replace('+00:00', 'Z'),
        "user": {"id": "test-user", "name": "Test User"}
    }

def test_account_creation():
    """Tests that an Account object is created successfully with a valid cookie."""
    account = Account("test-cookie")
    assert account.cookie == "test-cookie"

def test_account_creation_no_cookie():
    """Tests that creating an account with an empty cookie raises an error."""
    with pytest.raises(AccountError, match="Cookie is required"):
        Account("")

def test_refresh_session_success(mock_session_response):
    """Tests successful session refresh."""
    with requests_mock.Mocker() as m:
        m.get("https://labs.google/fx/api/auth/session", json=mock_session_response)

        account = Account("test-cookie")
        account.refresh_session()

        assert account.token == "test-token"
        assert account.user["id"] == "test-user"
        assert not account.is_token_expired()

def test_refresh_session_failure():
    """Tests session refresh failure due to a server error."""
    with requests_mock.Mocker() as m:
        m.get("https://labs.google/fx/api/auth/session", status_code=500)

        account = Account("test-cookie")
        with pytest.raises(AccountError, match="Authentication failed"):
            account.refresh_session()

def test_is_token_expired():
    """Tests the token expiration logic."""
    account = Account("test-cookie")

    # No token, should be expired
    assert account.is_token_expired()

    # Set a future expiry date
    account.token = "test-token"
    account.token_expiry = datetime.now(timezone.utc) + timedelta(hours=1)
    assert not account.is_token_expired()

    # Set a past expiry date
    account.token_expiry = datetime.now(timezone.utc) - timedelta(hours=1)
    assert account.is_token_expired()

def test_get_auth_headers(mock_session_response):
    """Tests that authentication headers are correctly generated."""
    with requests_mock.Mocker() as m:
        m.get("https://labs.google/fx/api/auth/session", json=mock_session_response)

        account = Account("test-cookie")
        headers = account.get_auth_headers()

        assert "Authorization" in headers
        assert headers["Authorization"] == "Bearer test-token"
        assert "Cookie" in headers
        assert headers["Cookie"] == "test-cookie"
