from fastapi import APIRouter, Depends, HTTPException, status

from app.brokers.dhan.errors import (
    DhanAuthenticationError,
    DhanConnectorError,
    DhanProtocolError,
)
from app.brokers.dhan.service import validate_dhan_profile
from app.core.config import get_settings
from app.core.secret_vault import EncryptedFileVault, VaultError
from app.core.security import require_admin

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_admin)])


def _vault() -> EncryptedFileVault:
    settings = get_settings()
    key = settings.vault_key_b64.get_secret_value() if settings.vault_key_b64 else None
    return EncryptedFileVault(settings.vault_path, key)


@router.get("/dhan/profile", tags=["Dhan read-only"])
async def read_dhan_profile():
    """Validate credentials via Dhan's read-only profile endpoint."""
    settings = get_settings()
    if not settings.dhan_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DHAN_CLIENT_ID is not configured",
        )
    try:
        return await validate_dhan_profile(
            _vault(),
            client_id=settings.dhan_client_id,
            base_url=settings.dhan_api_base_url,
            timeout_seconds=settings.dhan_timeout_seconds,
        )
    except VaultError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DhanAuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except DhanProtocolError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except DhanConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
