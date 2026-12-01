import json
import os

import pytest

from app.core.secret_vault import EncryptedFileVault, VaultError


def test_vault_round_trip_and_ciphertext_only(tmp_path):
    key = EncryptedFileVault.generate_key()
    path = tmp_path / "private" / "secrets.enc.json"
    vault = EncryptedFileVault(path, key)
    token = "fake-dhan-token-for-tests-123456"
    vault.put_dhan_token(token)

    stored = path.read_text()
    assert token not in stored
    assert vault.get_dhan_token() == token
    if os.name == "posix":
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.parent.stat().st_mode & 0o777 == 0o700


def test_wrong_key_cannot_decrypt(tmp_path):
    path = tmp_path / "secrets.enc.json"
    EncryptedFileVault(path, EncryptedFileVault.generate_key()).put_dhan_token(
        "fake-dhan-token-for-tests-123456"
    )
    other = EncryptedFileVault(path, EncryptedFileVault.generate_key())
    with pytest.raises(VaultError, match="decryption failed"):
        other.get_dhan_token()


def test_invalid_key_length_rejected(tmp_path):
    with pytest.raises(VaultError, match="32 bytes"):
        EncryptedFileVault(tmp_path / "vault.json", "a2V5")


def test_empty_token_rejected(tmp_path):
    vault = EncryptedFileVault(tmp_path / "vault.json", EncryptedFileVault.generate_key())
    with pytest.raises(VaultError):
        vault.put_dhan_token("")
