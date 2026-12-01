from app.brokers.dhan.client import DhanReadOnlyClient
from app.brokers.dhan.models import DhanProfileStatus
from app.core.secret_vault import EncryptedFileVault


async def validate_dhan_profile(
    vault: EncryptedFileVault,
    *,
    client_id: str,
    base_url: str,
    timeout_seconds: float,
) -> DhanProfileStatus:
    token = vault.get_dhan_token()
    client = DhanReadOnlyClient(
        client_id=client_id,
        access_token=token,
        base_url=base_url,
        timeout_seconds=timeout_seconds,
    )
    profile = await client.get_profile()
    return DhanProfileStatus.from_profile(profile)
