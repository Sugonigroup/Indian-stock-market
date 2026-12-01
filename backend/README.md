# TradeForge AI Backend — Bootstrap (D0–D2)

This is the first executable backend slice: FastAPI health endpoints, an encrypted local credential vault, and Dhan profile validation. It is deliberately not a trading or order-execution service.

## Requirements

- Python 3.12+
- A Dhan individual account with DhanHQ API access
- A Dhan access token generated through the official Dhan Web workflow
- A local secret manager or protected environment for the vault encryption key and admin API key

## Local setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
```

Generate a 256-bit vault key:

```bash
tradeforge vault-keygen
```

Copy the generated base64 value into `TRADEFORGE_VAULT_KEY_B64` in your local, ignored `.env` file. Generate the separate admin API key:

```bash
tradeforge admin-keygen
```

Set its output as `TRADEFORGE_ADMIN_API_KEY`. Set `DHAN_CLIENT_ID` to your Dhan client ID. Never commit the populated `.env` file or paste credentials into GitHub issues, PRs or chat.

Provision the access token with hidden terminal input:

```bash
tradeforge dhan set-token
```

The command prompts twice without echoing the token and stores only AES-256-GCM ciphertext in the vault file. The encryption key is not stored beside the ciphertext.

Validate the token:

```bash
tradeforge dhan validate
```

This performs only `GET https://api.dhan.co/v2/profile`. It does not place, modify or cancel orders. Dhan's manually generated individual access token is documented as valid for 24 hours; renew it through the official Dhan Web workflow and replace it locally when required.

## Docker Compose setup

Compose uses a named volume for the encrypted vault, so run the provisioning commands inside the same service image/volume:

```bash
docker compose build
docker compose run --rm api tradeforge vault-keygen
```

Store the generated key in your local ignored `.env` as `TRADEFORGE_VAULT_KEY_B64`. Also set `DHAN_CLIENT_ID` and generate/store `TRADEFORGE_ADMIN_API_KEY` using `tradeforge admin-keygen` (the command can be run in the same one-off container). Then provision the access token:

```bash
docker compose run --rm -it api tradeforge dhan set-token
docker compose run --rm api tradeforge dhan validate
docker compose up -d
```

The container runs as a non-root user. The named vault volume is mounted at `/var/lib/tradeforge`; its contents are not part of the image. The Docker build context excludes `.env`, local vault files and local development data.

## Run the API locally

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Health:

```bash
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
```

Owner-only Dhan profile check (the admin key is a separate local secret):

```bash
curl -H "X-TradeForge-Admin-Key: $TRADEFORGE_ADMIN_API_KEY" \
  http://127.0.0.1:8000/api/v1/dhan/profile
```

The Compose file binds the API to loopback only. Do not expose this service directly to the internet. Place it behind a TLS gateway with access restrictions before remote access.

## Tests and lint

```bash
make test
make lint
```

Tests use fake Dhan responses and synthetic tokens only. No real broker token is required.

## Security model and limitations

- Token provisioning is CLI-only in this bootstrap; no HTTP token-upload endpoint exists.
- AES-256-GCM encrypts the token at rest. File permissions are set to owner-only on POSIX.
- The vault master key is supplied separately via environment/secret manager.
- Only the Dhan connector code receives the token at runtime.
- The Dhan client exposes one read-only method: profile validation.
- Admin API access requires a separate secret key.
- The local encrypted-file vault is a bootstrap implementation, not a substitute for managed KMS/HSM in a production/SaaS deployment.
- MFA, persistent identity, database-backed audit, full rate limiting, market-data subscriptions and portfolio reads are subsequent milestones.
- The API readiness endpoint explicitly reports that database integration is not yet configured.
