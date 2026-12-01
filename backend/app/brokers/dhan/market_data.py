from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.brokers.dhan.errors import (
    DhanAuthenticationError,
    DhanEntitlementError,
    DhanProtocolError,
    DhanUnavailableError,
)

_ALLOWED_SEGMENTS = {
    "NSE_EQ", "NSE_FNO", "NSE_CURRENCY", "BSE_EQ", "BSE_FNO",
    "MCX_COMM", "IDX_I",
}
_ALLOWED_INSTRUMENTS = {
    "EQUITY", "FUTCOM", "FUTCUR", "FUTIDX", "FUTSTK",
    "INDEX", "OPTSTK", "OPTIDX",
}
_MAX_INSTRUMENTS = 100
_MAX_RESPONSE_BYTES = 8 * 1024 * 1024


class InstrumentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    exchange_segment: str = Field(alias="exchangeSegment")
    security_id: str = Field(alias="securityId", min_length=1, max_length=24)

    def validate_provider_values(self) -> None:
        if self.exchange_segment not in _ALLOWED_SEGMENTS:
            raise ValueError("Unsupported Dhan exchange segment")
        if not self.security_id.isdigit():
            raise ValueError("Security ID must contain digits only")


class HistoricalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    security_id: str = Field(min_length=1, max_length=24)
    exchange_segment: str
    instrument: str
    from_date: date
    to_date: date

    def validate_provider_values(self) -> None:
        if not self.security_id.isdigit():
            raise ValueError("Security ID must contain digits only")
        if self.exchange_segment not in _ALLOWED_SEGMENTS:
            raise ValueError("Unsupported Dhan exchange segment")
        if self.instrument not in _ALLOWED_INSTRUMENTS:
            raise ValueError("Unsupported Dhan instrument type")
        if self.from_date > self.to_date:
            raise ValueError("from_date must be on or before to_date")
        if (self.to_date - self.from_date).days > 3650:
            raise ValueError("Historical range exceeds the 10-year safety limit")


class NormalizedCandle(BaseModel):
    timestamp: str | None = None
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int | None = None
    open_interest: int | None = None


def _decimal(value: Any, field: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise DhanProtocolError(f"Dhan market data contains invalid {field}") from exc
    if not result.is_finite():
        raise DhanProtocolError(f"Dhan market data contains non-finite {field}")
    return result


class DhanMarketDataClient:
    """Closed-surface Dhan market-data adapter. No arbitrary-path or write methods."""

    def __init__(
        self,
        client_id: str,
        access_token: str,
        *,
        base_url: str = "https://api.dhan.co/v2",
        timeout_seconds: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        from urllib.parse import urlparse

        parsed = urlparse(base_url)
        if (
            parsed.scheme != "https" or parsed.hostname != "api.dhan.co"
            or parsed.path.rstrip("/") != "/v2" or parsed.username is not None
            or parsed.password is not None or parsed.port is not None
            or parsed.query or parsed.fragment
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

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        # The path is never caller-controlled; only methods below invoke this helper.
        if path not in {"/marketfeed/quote", "/marketfeed/ohlc",
                        "/charts/intraday", "/charts/historical"}:
            raise DhanProtocolError("Dhan market-data operation is not allowlisted")
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "access-token": self._access_token,
            "client-id": self._client_id,
        }
        try:
            async with httpx.AsyncClient(
                base_url=self._base_url, timeout=self._timeout,
                transport=self._transport, follow_redirects=False,
            ) as client:
                response = await client.post(path, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise DhanUnavailableError("Dhan market-data request timed out") from exc
        except httpx.HTTPError as exc:
            raise DhanUnavailableError("Dhan market-data service is unavailable") from exc

        if response.status_code in (401, 403):
            raise DhanAuthenticationError("Dhan rejected market-data credentials or entitlement")
        if response.status_code == 429:
            raise DhanUnavailableError("Dhan market-data rate limit reached")
        if response.status_code in (400, 422):
            raise DhanProtocolError("Dhan rejected the market-data request parameters")
        if response.status_code >= 500:
            raise DhanUnavailableError("Dhan market-data service returned a server error")
        if response.status_code != 200:
            raise DhanProtocolError("Dhan market-data request returned an unexpected status")
        if len(response.content) > _MAX_RESPONSE_BYTES:
            raise DhanProtocolError("Dhan market-data response exceeded the size limit")
        try:
            data = response.json()
        except ValueError as exc:
            raise DhanProtocolError("Dhan market-data response was not valid JSON") from exc
        if not isinstance(data, dict):
            raise DhanProtocolError("Dhan market-data response must be a JSON object")
        if data.get("status") in {"failure", "failed", "error"}:
            raise DhanEntitlementError("Dhan reported a market-data or entitlement failure")
        return data

    @staticmethod
    def _validate_instruments(securities: dict[str, list[str]]) -> dict[str, list[int]]:
        if not securities or len(securities) > len(_ALLOWED_SEGMENTS):
            raise ValueError("At least one supported segment is required")
        total = 0
        normalized: dict[str, list[int]] = {}
        for segment, ids in securities.items():
            if segment not in _ALLOWED_SEGMENTS or not ids:
                raise ValueError("Unsupported or empty Dhan exchange segment")
            if len(ids) != len(set(ids)) or any(not str(item).isdigit() for item in ids):
                raise ValueError("Security IDs must be unique digit strings")
            total += len(ids)
            normalized[segment] = [int(item) for item in ids]
        if total > _MAX_INSTRUMENTS:
            raise ValueError("A market-data request may contain at most 100 instruments")
        return normalized

    async def get_quote(self, securities: dict[str, list[str]]) -> dict[str, Any]:
        """Read LTP, OHLC, volume/OI and depth snapshot for entitled instruments."""
        return await self._post("/marketfeed/quote", self._validate_instruments(securities))

    async def get_ohlc(self, securities: dict[str, list[str]]) -> dict[str, Any]:
        """Read OHLC and LTP snapshot for entitled instruments."""
        return await self._post("/marketfeed/ohlc", self._validate_instruments(securities))

    async def get_intraday_history(
        self, *, security_id: str, exchange_segment: str, instrument: str,
    ) -> dict[str, Any]:
        if not security_id.isdigit() or exchange_segment not in _ALLOWED_SEGMENTS:
            raise ValueError("Unsupported security ID or exchange segment")
        if instrument not in _ALLOWED_INSTRUMENTS:
            raise ValueError("Unsupported Dhan instrument type")
        return await self._post("/charts/intraday", {
            "securityId": security_id,
            "exchangeSegment": exchange_segment,
            "instrument": instrument,
        })

    async def get_daily_history(
        self, *, security_id: str, exchange_segment: str, instrument: str,
        from_date: date, to_date: date, expiry_code: int = 0,
    ) -> dict[str, Any]:
        request = HistoricalRequest(
            security_id=security_id, exchange_segment=exchange_segment,
            instrument=instrument, from_date=from_date, to_date=to_date,
        )
        request.validate_provider_values()
        if expiry_code not in (0, 1, 2):
            raise ValueError("Unsupported Dhan expiry code")
        return await self._post("/charts/historical", {
            "securityId": request.security_id,
            "exchangeSegment": request.exchange_segment,
            "instrument": request.instrument,
            "expiryCode": expiry_code,
            "fromDate": request.from_date.isoformat(),
            "toDate": request.to_date.isoformat(),
        })

    async def get_option_chain(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError(
            "Option-chain endpoint contract is not yet frozen for this connector version"
        )
