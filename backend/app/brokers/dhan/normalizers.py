from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.brokers.dhan.errors import DhanProtocolError


class DataQuality(StrEnum):
    VALID = "VALID"
    STALE = "STALE"
    UNKNOWN_PROVIDER_TIME = "UNKNOWN_PROVIDER_TIME"


class NormalizedQuote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = "DHAN"
    exchange_segment: str
    security_id: str
    last_price: Decimal | None = None
    open: Decimal | None = None
    high: Decimal | None = None
    low: Decimal | None = None
    close: Decimal | None = None
    volume: int | None = None
    open_interest: int | None = None
    provider_time: datetime | None = None
    received_at: datetime
    quality: DataQuality


class NormalizedCandle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = "DHAN"
    exchange_segment: str
    security_id: str
    interval: str
    event_time: datetime
    received_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int | None = None
    open_interest: int | None = None


def _decimal(value: Any, field: str) -> Decimal | None:
    if value is None:
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise DhanProtocolError(f"Dhan payload contains invalid {field}") from exc
    if not result.is_finite():
        raise DhanProtocolError(f"Dhan payload contains non-finite {field}")
    return result


def _provider_datetime(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit()):
        epoch = float(value)
        # Dhan timestamps are seconds unless a millisecond epoch is explicitly supplied.
        if epoch > 100_000_000_000:
            epoch /= 1000
        try:
            return datetime.fromtimestamp(epoch, tz=UTC)
        except (OverflowError, OSError, ValueError) as exc:
            raise DhanProtocolError("Dhan payload contains invalid provider timestamp") from exc
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise DhanProtocolError("Dhan payload contains invalid provider timestamp") from exc
        if parsed.tzinfo is None:
            raise DhanProtocolError("Provider timestamp must include a timezone")
        return parsed.astimezone(UTC)
    raise DhanProtocolError("Dhan payload contains unsupported provider timestamp")


def normalize_quote_snapshot(
    payload: dict[str, Any],
    *,
    received_at: datetime | None = None,
    stale_after_seconds: int = 30,
) -> list[NormalizedQuote]:
    """Normalize Dhan /marketfeed/quote or /marketfeed/ohlc grouped responses."""
    if stale_after_seconds <= 0:
        raise ValueError("stale_after_seconds must be positive")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise DhanProtocolError("Dhan quote response is missing grouped data")
    received = received_at or datetime.now(UTC)
    if received.tzinfo is None:
        raise ValueError("received_at must be timezone-aware")
    output: list[NormalizedQuote] = []
    for segment, instruments in data.items():
        if not isinstance(instruments, dict):
            raise DhanProtocolError("Dhan quote segment payload is invalid")
        for security_id, item in instruments.items():
            if not str(security_id).isdigit() or not isinstance(item, dict):
                raise DhanProtocolError("Dhan quote instrument payload is invalid")
            ohlc = item.get("ohlc") or {}
            if not isinstance(ohlc, dict):
                raise DhanProtocolError("Dhan quote OHLC payload is invalid")
            provider_time = _provider_datetime(
                item.get("last_trade_time") or item.get("ltt") or item.get("timestamp")
            )
            quality = DataQuality.UNKNOWN_PROVIDER_TIME
            if provider_time is not None:
                age = (received.astimezone(UTC) - provider_time).total_seconds()
                quality = (
                    DataQuality.STALE
                    if age > stale_after_seconds or age < -5
                    else DataQuality.VALID
                )
            volume = item.get("volume")
            open_interest = item.get("oi") or item.get("open_interest")
            if volume is not None and (not isinstance(volume, int) or volume < 0):
                raise DhanProtocolError("Dhan quote volume is invalid")
            if open_interest is not None and (
                not isinstance(open_interest, int) or open_interest < 0
            ):
                raise DhanProtocolError("Dhan quote open interest is invalid")
            output.append(NormalizedQuote(
                exchange_segment=str(segment),
                security_id=str(security_id),
                last_price=_decimal(item.get("last_price"), "last_price"),
                open=_decimal(ohlc.get("open"), "open"),
                high=_decimal(ohlc.get("high"), "high"),
                low=_decimal(ohlc.get("low"), "low"),
                close=_decimal(ohlc.get("close"), "close"),
                volume=volume,
                open_interest=open_interest,
                provider_time=provider_time,
                received_at=received.astimezone(UTC),
                quality=quality,
            ))
    return output


def normalize_historical_candles(
    payload: dict[str, Any],
    *,
    exchange_segment: str,
    security_id: str,
    interval: str,
    received_at: datetime | None = None,
) -> list[NormalizedCandle]:
    """Normalize Dhan's parallel-array OHLC history response without float coercion."""
    received = received_at or datetime.now(UTC)
    if received.tzinfo is None:
        raise ValueError("received_at must be timezone-aware")
    fields = ("open", "high", "low", "close")
    arrays = {name: payload.get(name) for name in fields}
    if any(not isinstance(values, list) for values in arrays.values()):
        raise DhanProtocolError("Dhan historical response is missing OHLC arrays")
    timestamps = payload.get("timestamp") or payload.get("time")
    if not isinstance(timestamps, list):
        raise DhanProtocolError("Dhan historical response is missing timestamp array")
    lengths = {len(values) for values in arrays.values()} | {len(timestamps)}
    if len(lengths) != 1:
        raise DhanProtocolError("Dhan historical response arrays have inconsistent lengths")
    volumes = payload.get("volume")
    open_interests = payload.get("open_interest") or payload.get("oi")
    if volumes is not None and (not isinstance(volumes, list) or len(volumes) != len(timestamps)):
        raise DhanProtocolError("Dhan historical volume array has inconsistent length")
    if open_interests is not None and (
        not isinstance(open_interests, list) or len(open_interests) != len(timestamps)
    ):
        raise DhanProtocolError("Dhan historical OI array has inconsistent length")
    output: list[NormalizedCandle] = []
    for index, stamp in enumerate(timestamps):
        event_time = _provider_datetime(stamp)
        if event_time is None:
            raise DhanProtocolError("Dhan historical candle has no timestamp")
        volume = volumes[index] if volumes is not None else None
        oi = open_interests[index] if open_interests is not None else None
        if volume is not None and (not isinstance(volume, int) or volume < 0):
            raise DhanProtocolError("Dhan historical volume is invalid")
        if oi is not None and (not isinstance(oi, int) or oi < 0):
            raise DhanProtocolError("Dhan historical OI is invalid")
        output.append(NormalizedCandle(
            exchange_segment=exchange_segment,
            security_id=security_id,
            interval=interval,
            event_time=event_time,
            received_at=received.astimezone(UTC),
            open=_decimal(arrays["open"][index], "open"),
            high=_decimal(arrays["high"][index], "high"),
            low=_decimal(arrays["low"][index], "low"),
            close=_decimal(arrays["close"][index], "close"),
            volume=volume,
            open_interest=oi,
        ))
    return output
