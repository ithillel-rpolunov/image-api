import requests
from datetime import datetime, timedelta

DEFAULT_HEADER = {
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.5",
    "Content-Type": "application/json",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}

class AccountError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.name = 'AccountError'

class Account:
    def __init__(self, cookie: str):
        if not cookie or not cookie.strip():
            raise AccountError("Cookie is required and cannot be empty")
        self.cookie = cookie
        self.user = None
        self.token = None
        self.token_expiry = None

    def refresh_session(self):
        """Re-generates and updates authorization token internally."""
        try:
            response = requests.get(
                "https://labs.google/fx/api/auth/session",
                headers={**DEFAULT_HEADER, "Cookie": self.cookie}
            )
            response.raise_for_status()  # Raises HTTPError for bad responses (4xx or 5xx)
            session_data = response.json()

            if not all(k in session_data for k in ["access_token", "expires", "user"]):
                raise AccountError("Invalid session response: missing required fields")

            self.user = session_data["user"]
            self.token = session_data["access_token"]
            self.token_expiry = datetime.fromisoformat(session_data["expires"].replace("Z", "+00:00"))

        except requests.exceptions.RequestException as e:
            raise AccountError(f"Authentication failed: {e}")
        except ValueError:
            raise AccountError("Failed to parse session expiry date")


    def is_token_expired(self, buffer: int = 30) -> bool:
        """Check if current authorization token is expired."""
        if not self.token or not self.token_expiry:
            return True

        return self.token_expiry <= datetime.now().astimezone() + timedelta(seconds=buffer)

    def get_auth_headers(self) -> dict:
        """Returns headers object for authenticated requests."""
        if not self.token:
            self.refresh_session()

        if self.is_token_expired():
            self.refresh_session()

        if not self.token:
            raise AccountError("Token is still missing after refresh")

        return {
            **DEFAULT_HEADER,
            "Cookie": self.cookie,
            "Authorization": f"Bearer {self.token}",
        }
