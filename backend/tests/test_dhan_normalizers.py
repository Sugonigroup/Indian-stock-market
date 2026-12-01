from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.brokers.dhan.errors import DhanProtocolError
from app.brokers.dhan.normalizers import (
    DataQuality,
    normalize_historical_candles,
    normalize_quote_snapshot,
)


def test_normalizes_quote_without_float_rounding_and_marks_unknown_time():
    received = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    result = normalize_quote_snapshot(
        {"data": {"NSE_EQ": {"11536": {
            "last_price": 123.45,
            "ohlc": {"open": 120, "high": 125, "low": 119, "close": 121},
            "volume": 1000,
        }}}},
        received_at=received,
    )
    assert len(result) == 1
    assert result[0].last_price == Decimal("123.45")
    assert result[0].quality == DataQuality.UNKNOWN_PROVIDER_TIME


def test_marks_old_provider_quote_stale():
    received = datetime(2026, 12, 1, 10, 0, 30, tzinfo=UTC)
    result = normalize_quote_snapshot(
        {"data": {"NSE_EQ": {"11536": {
            "last_price": 123.45, "last_trade_time": "2026-12-01T09:59:00+00:00",
        }}}},
        received_at=received,
        stale_after_seconds=30,
    )
    assert result[0].quality == DataQuality.STALE


def test_normalizes_historical_parallel_arrays():
    result = normalize_historical_candles(
        {
            "open": [100.1, 101.2],
            "high": [102.0, 103.0],
            "low": [99.0, 100.5],
            "close": [101.5, 102.5],
            "volume": [1000, 1200],
            "timestamp": [1796128200, 1796128260],
        },
        exchange_segment="NSE_EQ",
        security_id="11536",
        interval="1m",
        received_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
    )
    assert len(result) == 2
    assert result[0].open == Decimal("100.1")
    assert result[0].volume == 1000
    assert result[0].event_time.tzinfo == UTC


def test_rejects_inconsistent_historical_array_lengths():
    with pytest.raises(DhanProtocolError, match="inconsistent lengths"):
        normalize_historical_candles(
            {"open": [1], "high": [1], "low": [1], "close": [1, 2], "timestamp": [1]},
            exchange_segment="NSE_EQ",
            security_id="11536",
            interval="1m",
        )


def test_rejects_naive_received_timestamp():
    with pytest.raises(ValueError, match="timezone-aware"):
        normalize_quote_snapshot(
            {"data": {}}, received_at=datetime(2026, 12, 1, 10, 0)
        )
