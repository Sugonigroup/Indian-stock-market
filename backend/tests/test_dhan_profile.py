import httpx
import pytest
import respx

from app.brokers.dhan.client import DhanReadOnlyClient
from app.brokers.dhan.errors import DhanAuthenticationError, DhanProtocolError

CLIENT_ID = "1100000001"
TOKEN = "fake-dhan-token-for-tests-123456"
PROFILE = {
    "dhanClientId": CLIENT_ID,
    "tokenValidity": "30/03/2025 15:37",
    "activeSegment": "Equity, Derivative, Currency, Commodity",
    "dataPlan": "Active",
    "dataValidity": "2024-12-05 09:37:52.0",
    "ddpi": "Active",
    "mtf": "Inactive",
}


@pytest.mark.asyncio
@respx.mock
async def test_profile_validation_uses_read_only_get():
    route = respx.get("https://api.dhan.co/v2/profile").mock(
        return_value=httpx.Response(200, json=PROFILE)
    )
    client = DhanReadOnlyClient(CLIENT_ID, TOKEN)
    profile = await client.get_profile()
    assert route.called
    request = route.calls.last.request
    assert request.headers["access-token"] == TOKEN
    assert request.headers["dhanClientId"] == CLIENT_ID
    assert profile.dhan_client_id == CLIENT_ID


@pytest.mark.asyncio
@respx.mock
async def test_invalid_credentials_are_sanitized():
    respx.get("https://api.dhan.co/v2/profile").mock(
        return_value=httpx.Response(401, json={"errorMessage": "sensitive response"})
    )
    client = DhanReadOnlyClient(CLIENT_ID, TOKEN)
    with pytest.raises(DhanAuthenticationError) as error:
        await client.get_profile()
    assert TOKEN not in str(error.value)
    assert "sensitive response" not in str(error.value)


@pytest.mark.asyncio
@respx.mock
async def test_profile_identity_mismatch_rejected():
    wrong = {**PROFILE, "dhanClientId": "9999999999"}
    respx.get("https://api.dhan.co/v2/profile").mock(
        return_value=httpx.Response(200, json=wrong)
    )
    client = DhanReadOnlyClient(CLIENT_ID, TOKEN)
    with pytest.raises(DhanProtocolError, match="identity"):
        await client.get_profile()


def test_non_official_api_host_is_rejected():
    with pytest.raises(ValueError, match="official HTTPS"):
        DhanReadOnlyClient(CLIENT_ID, TOKEN, base_url="https://example.com/v2")
