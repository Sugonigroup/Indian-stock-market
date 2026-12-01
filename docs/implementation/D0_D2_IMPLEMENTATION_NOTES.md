# D0–D2 Implementation Notes

**Branch:** `feat/tradeforge-master-architecture-dhan-readonly`  
**Status:** <badge>CI lint and automated tests passing</badge>  
**Verified commit:** `3ecf36989190ca904760f41dabf94a13c4a8ae60`  
**Scope:** Backend foundation, encrypted credential vault and Dhan profile validation only.

## Implemented

### D0 — Baseline
- Python 3.12 backend package and dependency declaration.
- FastAPI application entry point and liveness/readiness endpoints.
- Ruff + pytest CI workflow.
- Environment template and secret/local-data ignore rules.
- Dockerfile and loopback-bound Compose deployment.
- Docker build context excludes local environment and vault files.

### D1 — Secure backend and vault foundation
- AES-256-GCM encrypted file vault.
- 256-bit key generation command.
- Random 96-bit nonce per encryption.
- Fixed additional authenticated data binding the ciphertext to the Dhan access-token purpose.
- Atomic file replacement and POSIX directory/file permissions (0700/0600).
- Master key supplied out-of-band via environment/secret manager; never stored beside ciphertext.
- Owner-only CLI token provisioning with hidden input and confirmation.
- Separate admin API key generation and API gate for profile validation.
- No HTTP endpoint accepts or returns the Dhan token.

### D2 — Dhan profile validation
- Narrow `DhanReadOnlyClient` with only `get_profile()`.
- Fixed official HTTPS API host and v2 path.
- GET `/profile` only; no generic HTTP request method.
- Access token and configured Dhan client ID sent in headers.
- Response schema validation and configured-account identity match.
- Sanitized status output; no raw response body or auth header in application errors.
- Unit/contract-style tests use synthetic token and fixture response.

## Local operator procedure

1. Install Python 3.12+ and enter `backend/`.
2. Create virtual environment and install `.[dev]`.
3. Copy `.env.example` to local `.env`.
4. Run `tradeforge vault-keygen`; store the output in a local secret manager and set `TRADEFORGE_VAULT_KEY_B64`.
5. Set `DHAN_CLIENT_ID`.
6. Run `tradeforge admin-keygen`; set its output as `TRADEFORGE_ADMIN_API_KEY`.
7. Run `tradeforge dhan set-token` and paste the token only into the hidden terminal prompt.
8. Run `tradeforge dhan validate`.
9. Start the API bound to loopback; use the admin header only from trusted local tooling or a TLS-protected gateway.

Dhan's current individual-user docs state that a manually generated access token is valid for 24 hours. Generate it from Dhan Web and replace it locally as needed; this bootstrap does not automate PIN/TOTP or OAuth token generation. See [Dhan authentication](https://dhanhq.co/docs/v2/authentication/).

## Not implemented yet

- Persistent database, migrations or database-backed audit.
- Full owner identity/MFA/session management.
- Managed KMS/HSM integration or vault key rotation.
- Dhan market feed, historical data, instrument master or portfolio reads.
- Distributed rate limiting (profile validation is manual/owner-triggered in this milestone).
- Broker account synchronization and reconciliation.
- Live or paper order execution.

## Verification evidence

- CI workflow: `.github/workflows/backend-ci.yml`.
- Ruff lint and pytest both passed on the verified commit: [GitHub Actions run](https://github.com/Sugonigroup/Indian-stock-market/actions/runs/46594901545).
- Tests: `backend/tests/`.
- Tests use synthetic tokens and mocked Dhan responses only.
- No live Dhan credentials were used in automated tests.
- A passing CI run validates lint and automated tests; it does not validate a live Dhan account.
- A live profile validation requires the owner to provision their own token locally; do not request or transmit it in chat or GitHub.
