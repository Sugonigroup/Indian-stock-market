from datetime import date

import httpx
import pytest
import respx

from app.brokers.dhan.market_data import DhanMarketDataClient

CLIENT_ID = "1100000001"
TOKEN = "fake-market-data-token"


@pytest.mark.asyncio
@respx.mock
async def test_quote_uses_fixed_read_only_post_and_headers():
    route = respx.post("https://api.dhan.co/v2/marketfeed/quote").mock(
        return_value=httpx.Response(200, json={"data": {"NSE_EQ": {"11536": {"last_price": 123.4}}}})
    )
    client = DhanMarketDataClient(CLIENT_ID, TOKEN)
    result = await client.get_quote({"NSE_EQ": ["11536"]})
    assert route.called
    request = route.calls.last.request
    assert request.headers["access-token"] == TOKEN
    assert request.headers["client-id"] == CLIENT_ID
    assert request.read() == b'{"NSE_EQ":[11536]}'
    assert result["data"]["NSE_EQ"]["11536"]["last_price"] == 123.4


@pytest.mark.asyncio
@respx.mock
async def test_ohlc_endpoint_is_allowlisted():
    route = respx.post("https://api.dhan.co/v2/marketfeed/ohlc").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    await DhanMarketDataClient(CLIENT_ID, TOKEN).get_ohlc({"NSE_EQ": ["11536"]})
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_daily_history_validates_dates_and_uses_documented_payload():
    route = respx.post("https://api.dhan.co/v2/charts/historical").mock(
        return_value=httpx.Response(200, json={"open": [], "high": [], "low": [], "close": []})
    )
    await DhanMarketDataClient(CLIENT_ID, TOKEN).get_daily_history(
        security_id="11536", exchange_segment="NSE_EQ", instrument="EQUITY",
        from_date=date(2026, 1, 1), to_date=date(2026, 1, 31),
    )
    assert route.called
    assert route.calls.last.request.read() == (
        b'{"securityId":"11536","exchangeSegment":"NSE_EQ","instrument":"EQUITY",'
        b'"expiryCode":0,"fromDate":"2026-01-01","toDate":"2026-01-31"}'
    )


def test_rejects_unknown_segment_and_excessive_batch():
    client = DhanMarketDataClient(CLIENT_ID, TOKEN)
    with pytest.raises(ValueError):
        client._validate_instruments({"UNKNOWN": ["123"]})
    with pytest.raises(ValueError):
        client._validate_instruments({"NSE_EQ": [str(i) for i in range(101)]})


def test_rejects_non_numeric_security_id():
    with pytest.raises(ValueError):
        DhanMarketDataClient._validate_instruments({"NSE_EQ": ["ABC"]})


def test_market_data_surface_has_no_mutation_methods():
    public_methods = {
        name for name in dir(DhanMarketDataClient)
        if not name.startswith("_") and callable(getattr(DhanMarketDataClient, name))
    }
    assert public_methods == {
        "get_quote", "get_ohlc", "get_intraday_history", "get_daily_history",
        "get_option_chain",
    }
    assert not {"place_order", "modify_order", "cancel_order"}.intersection(public_methods)
