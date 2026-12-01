import asyncio
import getpass
import secrets

import typer

from app.brokers.dhan.errors import DhanConnectorError
from app.brokers.dhan.service import validate_dhan_profile
from app.core.config import get_settings
from app.core.secret_vault import EncryptedFileVault, VaultError
from app.core.security import generate_admin_key

app = typer.Typer(no_args_is_help=True, help="TradeForge AI secure owner CLI")
dhan_app = typer.Typer(no_args_is_help=True, help="Dhan read-only connector commands")
app.add_typer(dhan_app, name="dhan")


def _vault() -> EncryptedFileVault:
    settings = get_settings()
    key = settings.vault_key_b64.get_secret_value() if settings.vault_key_b64 else None
    return EncryptedFileVault(settings.vault_path, key)


@app.command("vault-keygen")
def vault_keygen() -> None:
    """Generate a new 256-bit vault key. Store it in your local secret manager."""
    typer.echo(EncryptedFileVault.generate_key())


@app.command("admin-keygen")
def admin_keygen() -> None:
    """Generate the separate owner/admin API key."""
    typer.echo(generate_admin_key())


@dhan_app.command("set-token")
def dhan_set_token() -> None:
    """Read an access token without echo and encrypt it in the local vault."""
    try:
        token = getpass.getpass("Paste Dhan access token (input hidden): ")
        confirmation = getpass.getpass("Confirm Dhan access token (input hidden): ")
        if not secrets.compare_digest(token, confirmation):
            raise typer.BadParameter("Token entries did not match")
        _vault().put_dhan_token(token)
        typer.echo("Dhan access token encrypted and stored. Token value was not displayed.")
    except VaultError as exc:
        raise typer.BadParameter(str(exc)) from exc


@dhan_app.command("validate")
def dhan_validate() -> None:
    """Validate the vaulted token using the read-only Dhan profile endpoint."""
    settings = get_settings()
    if not settings.dhan_client_id:
        raise typer.BadParameter("Set DHAN_CLIENT_ID in the local environment")
    try:
        result = asyncio.run(
            validate_dhan_profile(
                _vault(),
                client_id=settings.dhan_client_id,
                base_url=settings.dhan_api_base_url,
                timeout_seconds=settings.dhan_timeout_seconds,
            )
        )
        typer.echo(result.model_dump_json(indent=2))
    except (VaultError, DhanConnectorError) as exc:
        raise typer.BadParameter(f"Dhan validation failed: {exc}") from exc
    except Exception as exc:
        # Never print unexpected exception details that may contain request context.
        raise typer.BadParameter(
            f"Dhan validation failed: {exc.__class__.__name__}"
        ) from exc
