from urllib.parse import urlparse

import httpx

from app.brokers.dhan.errors import (
    DhanAuthenticationError,
    DhanProtocolError,
    DhanUnavailableError,
)
from app.brokers.dhan.models import DhanProfile


class DhanReadOnlyClient:
    """Intentionally narrow Dhan client exposing profile validation only."""

    def __init__(
        self,
        client_id: str,
        access_token: str,
        *,
        base_url: str = "https://api.dhan.co/v2",
        timeout_seconds: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        parsed = urlparse(base_url)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "api.dhan.co"
            or parsed.path.rstrip("/") != "/v2"
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Dhan API base URL must be exactly the official HTTPS v2 endpoint")
        if not client_id or not access_token:
            raise ValueError("Dhan client ID and access token are required")
        if timeout_seconds <= 0 or timeout_seconds > 60:
            raise ValueError("Dhan timeout must be between 0 and 60 seconds")
        self._client_id = client_id
        self._access_token = access_token
        self._base_url = base_url.rstrip("/")
        self._timeout = httpx.Timeout(timeout_seconds, connect=min(timeout_seconds, 5.0))
        self._transport = transport

    async def get_profile(self) -> DhanProfile:
        headers = {
            "Accept": "application/json",
            "access-token": self._access_token,
            "dhanClientId": self._client_id,
        }
        try:
            async with httpx.AsyncClient(
                base_url=self._base_url,
                timeout=self._timeout,
                transport=self._transport,
                follow_redirects=False,
            ) as client:
                response = await client.get("/profile", headers=headers)
        except httpx.TimeoutException as exc:
            raise DhanUnavailableError("Dhan profile request timed out") from exc
        except httpx.HTTPError as exc:
            raise DhanUnavailableError("Dhan profile service is unavailable") from exc

        if response.status_code in (401, 403):
            raise DhanAuthenticationError("Dhan rejected the supplied credentials")
        if response.status_code == 429:
            raise DhanUnavailableError("Dhan API rate limit reached")
        if response.status_code >= 500:
            raise DhanUnavailableError("Dhan profile service returned a server error")
        if response.status_code != 200:
            raise DhanProtocolError("Dhan profile request returned an unexpected status")

        try:
            payload = response.json()
            profile = DhanProfile.model_validate(payload)
        except Exception as exc:
            message = "Dhan profile response did not match the expected schema"
            raise DhanProtocolError(message) from exc

        if profile.dhan_client_id != self._client_id:
            raise DhanProtocolError("Dhan profile identity does not match configured client")
        return profile
