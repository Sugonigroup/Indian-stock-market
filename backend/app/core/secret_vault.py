"""Small encrypted local vault for the single-owner bootstrap.

Production deployments should use a managed KMS/HSM-backed vault. The master
key is supplied out-of-band through TRADEFORGE_VAULT_KEY_B64 and is never
written beside the ciphertext.
"""
import base64
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

AAD = b"tradeforge-ai:v1:dhan:access-token"


class VaultError(RuntimeError):
    pass


class EncryptedFileVault:
    def __init__(self, path: Path, key_b64: str | None) -> None:
        self.path = path
        if not key_b64:
            raise VaultError("Vault key is not configured")
        try:
            key = base64.b64decode(key_b64, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise VaultError("Vault key must be valid base64") from exc
        if len(key) != 32:
            raise VaultError("Vault key must decode to exactly 32 bytes")
        self._cipher = AESGCM(key)

    @staticmethod
    def generate_key() -> str:
        return base64.b64encode(AESGCM.generate_key(bit_length=256)).decode("ascii")

    def put_dhan_token(self, token: str) -> None:
        if not token or token.strip() != token or len(token) < 16:
            raise VaultError("Access token is empty or has an invalid shape")
        nonce = os.urandom(12)
        ciphertext = self._cipher.encrypt(nonce, token.encode("utf-8"), AAD)
        payload = {
            "version": 1,
            "algorithm": "AES-256-GCM",
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        }
        self._atomic_write(payload)

    def get_dhan_token(self) -> str:
        payload = self._read()
        try:
            if payload.get("version") != 1 or payload.get("algorithm") != "AES-256-GCM":
                raise VaultError("Unsupported vault format")
            nonce = base64.b64decode(payload["nonce"], validate=True)
            ciphertext = base64.b64decode(payload["ciphertext"], validate=True)
            if len(nonce) != 12:
                raise VaultError("Invalid vault nonce")
            return self._cipher.decrypt(nonce, ciphertext, AAD).decode("utf-8")
        except VaultError:
            raise
        except Exception as exc:
            # Do not include payload, ciphertext, key or cryptographic exception text.
            raise VaultError("Vault authentication/decryption failed") from exc

    def delete_dhan_token(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except OSError as exc:
            raise VaultError("Unable to remove encrypted vault file") from exc

    def _read(self) -> dict[str, Any]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise VaultError("Dhan token is not provisioned") from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise VaultError("Vault file cannot be read") from exc

    def _atomic_write(self, payload: dict[str, Any]) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(self.path.parent, 0o700)
        except OSError:
            pass
        fd, temporary_name = tempfile.mkstemp(prefix=".vault-", dir=self.path.parent)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(payload, stream, separators=(",", ":"))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, self.path)
            os.chmod(self.path, 0o600)
        except Exception:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
            raise
