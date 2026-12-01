from datetime import date

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.brokers.dhan.errors import DhanConnectorError
from app.brokers.dhan.market_data import DhanMarketDataClient
from app.core.config import get_settings
from app.core.secret_vault import EncryptedFileVault, VaultError

router = APIRouter(prefix="/api/v1/dhan/market", tags=["Dhan market data"])


class SecuritiesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    securities: dict[str, list[str]] = Field(min_length=1)


class HistoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    security_id: str
    exchange_segment: str
    instrument: str
    from_date: date | None = None
    to_date: date | None = None


def _client() -> DhanMarketDataClient:
    settings = get_settings()
    if not settings.dhan_client_id:
        raise HTTPException(status_code=503, detail="DHAN_CLIENT_ID is not configured")
    key = settings.vault_key_b64.get_secret_value() if settings.vault_key_b64 else None
    try:
        token = EncryptedFileVault(settings.vault_path, key).get_dhan_token()
    except VaultError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return DhanMarketDataClient(
        settings.dhan_client_id,
        token,
        base_url=settings.dhan_api_base_url,
        timeout_seconds=settings.dhan_timeout_seconds,
    )


def _map_error(exc: DhanConnectorError) -> HTTPException:
    from app.brokers.dhan.errors import DhanAuthenticationError, DhanProtocolError

    if isinstance(exc, DhanAuthenticationError):
        return HTTPException(status_code=401, detail=str(exc))
    if isinstance(exc, DhanProtocolError):
        return HTTPException(status_code=502, detail=str(exc))
    return HTTPException(status_code=503, detail=str(exc))


@router.post("/quote")
async def get_quote_snapshot(request: SecuritiesRequest):
    try:
        return await _client().get_quote(request.securities)
    except (ValueError, DhanConnectorError) as exc:
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        raise _map_error(exc) from exc


@router.post("/ohlc")
async def get_ohlc_snapshot(request: SecuritiesRequest):
    try:
        return await _client().get_ohlc(request.securities)
    except (ValueError, DhanConnectorError) as exc:
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        raise _map_error(exc) from exc


@router.post("/history/intraday")
async def get_intraday_history(request: HistoryRequest):
    try:
        return await _client().get_intraday_history(
            security_id=request.security_id,
            exchange_segment=request.exchange_segment,
            instrument=request.instrument,
        )
    except (ValueError, DhanConnectorError) as exc:
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        raise _map_error(exc) from exc


@router.post("/history/daily")
async def get_daily_history(request: HistoryRequest):
    if request.from_date is None or request.to_date is None:
        raise HTTPException(status_code=422, detail="from_date and to_date are required")
    try:
        return await _client().get_daily_history(
            security_id=request.security_id,
            exchange_segment=request.exchange_segment,
            instrument=request.instrument,
            from_date=request.from_date,
            to_date=request.to_date,
        )
    except (ValueError, DhanConnectorError) as exc:
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        raise _map_error(exc) from exc
