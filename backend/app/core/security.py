import hmac
import secrets

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


async def require_admin(x_tradeforge_admin_key: str | None = Header(default=None)) -> None:
    configured = get_settings().admin_api_key
    if configured is None or not configured.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Owner API authentication is not configured",
        )
    if x_tradeforge_admin_key is None or not hmac.compare_digest(
        x_tradeforge_admin_key, configured.get_secret_value()
    ):
        # Constant-time comparison; never echo the supplied key.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")


def generate_admin_key() -> str:
    return secrets.token_urlsafe(48)
