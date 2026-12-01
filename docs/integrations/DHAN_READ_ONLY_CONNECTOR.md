# DhanHQ — Read-Only Connector Specification

**Status:** Implementation specification v1.0  
**Repository:** `Sugonigroup/Indian-stock-market`  
**Branch:** `feat/tradeforge-master-architecture-dhan-readonly`  
**Scope:** One personal Dhan account; read-only access only  
**Date:** 2026-12-01

## 1. Purpose and non-negotiable scope

Implement a secure DhanHQ API v2 adapter to ingest allowed account metadata, market data and read-only broker account information into TradeForge AI.

### 1.1 Allowed operation families

Only implement an endpoint after its current official path, method, request schema, response schema, entitlement and rate limit have been verified from Dhan's current documentation:

- Authentication health/profile validation.
- Instrument/security master download if officially available and permitted.
- Market quote/OHLC/depth snapshots where entitlement permits.
- Live market-data WebSocket subscriptions where entitlement permits.
- Historical intraday and daily data where entitlement permits.
- Option chain and Greeks where available and entitled.
- Read-only holdings, positions, funds/margin, order book and trade book endpoints.

### 1.2 Explicitly prohibited operations

The read-only connector must not implement or expose:
- Place order.
- Modify order.
- Cancel order.
- Super-order mutations.
- Forever/GTT/conditional order mutations.
- Multi-order/basket submission.
- Position conversion or exit.
- Funds transfer, pledge, EDIS or any account-changing action.
- Static-IP set/modify operations.
- Arbitrary HTTP request proxy.

No API route, generic client method, tool registry entry or AI tool may reach these operations. Do not import order-writing methods from the Dhan SDK. Prefer a small internal HTTP/WebSocket adapter over exposing a broad SDK object. Static-IP status reads may be considered only if the account needs them; static-IP write methods remain prohibited.

## 2. Official references and verified facts

Current official documentation checked for this specification:

- [DhanHQ Authentication](https://docs.dhanhq.co/api/v2/authentication/)
- [DhanHQ API documentation](https://docs.dhanhq.co/api/v2/)
- [DhanHQ API releases](https://docs.dhanhq.co/api/v2/releases/)
- [DhanHQ live market feed](https://docs.dhanhq.co/api/v2/marketfeed/)
- [DhanHQ historical data](https://docs.dhanhq.co/api/v2/historical-data/)
- [DhanHQ portfolio](https://docs.dhanhq.co/api/v2/portfolio/)
- [DhanHQ rate limits](https://docs.dhanhq.co/api/v2/rate-limits/)
- [Dhan support: API rate limits](https://dhan.co/support/platforms/dhanhq-api/what-are-the-api-rate-limits-for-dhan/)

Verified at review time:
- Access tokens are sent with API requests and are time-limited. Dhan's authentication docs describe 24-hour validity for the manually generated individual access token and an API-key/secret consent flow for individuals.
- The docs distinguish Individual users from Partners. Personal API use must not be treated as authorization for a commercial platform serving customers.
- Dhan profile endpoint is documented as a simple GET for token/account setup validity. It reports client/profile and data-plan status fields.
- Dhan's releases document a 24-hour access-token validity policy and static-IP requirement for order APIs. Static IP is not stated as required for account/market-data GET reads; confirm current requirements for every endpoint.
- Dhan documents Data API separately from Trading API, with data entitlements/subscriptions that may be required.
- Published Dhan support information lists separate rate classes for non-trading, order, data and quote APIs. The exact limits must be read from the current official rate-limit page before coding and stored as config, not hardcoded as permanent truth.
- Current docs advertise live quote/depth, option chain and historical OHLC APIs, plus WebSocket live feeds. The exact feed modes, payloads and account entitlements must be verified in implementation.

Important: This document intentionally avoids hardcoding inferred endpoint details where the exact API contract has not been captured. Build must fetch and record official schemas before each endpoint adapter is implemented.

## 3. Authentication and secrets lifecycle

### 3.1 Supported initial flow

For the personal V1, use the Dhan individual user's documented access-token flow. Prefer manual token provisioning through Dhan Web initially. The app provides a secure owner-only form to submit the access token into the server-side vault, never storing it in browser local storage or returning it to the UI.

A later API-key/secret OAuth consent flow may be implemented after its full redirect, callback state, CSRF, code exchange, token refresh/renewal and policy details are reviewed. Do not collect Dhan password, PIN or OTP in TradeForge AI.

### 3.2 Token record

Store the token value only in the encrypted secret vault. Database stores metadata/reference only:

- broker_connection_id
- secret_reference_id
- token_issued_at
- token_expires_at (if known from API response/owner input)
- token_last_validated_at
- token_status: UNKNOWN | VALID | EXPIRING | EXPIRED | REVOKED | INVALID
- last_validation_error_code (sanitized)
- last_successful_read_at
- created_at / updated_at

Never persist:
- plaintext access token in SQL
- API secret in SQL
- PIN, password, OTP or TOTP seed
- full Authorization/access-token header in logs or traces

### 3.3 Validation process

1. Owner submits a token over authenticated HTTPS.
2. API validates shape without logging value.
3. Secret service encrypts and stores it; returns opaque reference.
4. Connector requests temporary runtime access to secret using service identity.
5. Connector calls the official profile GET endpoint.
6. Validate response schema and expected client/account identity without exposing full identifiers.
7. Persist sanitized profile metadata and token validity.
8. Return status only: valid/invalid/expiry/data-plan status.
9. If invalid/expired, stop authenticated reads and notify owner for re-authentication.
10. Never attempt password/PIN/TOTP login automation in initial implementation.

### 3.4 Credential access policy

- Only Dhan connector process identity can decrypt the Dhan access token.
- Connector process may only make outbound calls to approved Dhan API hosts.
- No generic URL parameter; fixed base URL from configuration.
- Frontend receives connection status, not token or token fragment.
- AI gateway and research workers receive normalized data only.
- Redact request headers before telemetry/export.
- Use envelope encryption; key material stored separately from ciphertext. Use KMS where available; protect local dev secrets with non-production mechanism.
- Provide revoke/delete flow that removes the secret reference and connector access.
- Token rotation/replacement is an explicit owner action in V1.

## 4. Read-only API operation registry

Implement a closed registry similar to:

| Internal operation | Dhan API family | Expected use | Gate |
|---|---|---|---|
| `profile.validate` | Profile GET | Token and account health | Implement first |
| `instruments.sync` | Official instrument master source | Security ID mapping | Verify official file/source and rights |
| `market.quote.read` | Market Feed quote GET/POST as documented | Snapshot quotes | Data entitlement |
| `market.ohlc.read` | Market Feed OHLC endpoint | OHLC and LTP | Data entitlement |
| `market.depth.read` | Market Feed depth endpoint/WebSocket mode | Depth snapshots | Data entitlement and payload validation |
| `market.websocket.subscribe` | WebSocket feed | Streaming quotes/trades/depth | Data entitlement/connection rules |
| `market.historical.intraday.read` | Historical intraday API | Intraday bars and OI where supported | Entitlement, limits and date range |
| `market.historical.daily.read` | Historical daily API | Daily bars and OI where supported | Entitlement |
| `market.option_chain.read` | Option-chain API | Chain/Greeks | Entitlement and supported underlyings |
| `account.holdings.read` | Holdings GET | Holdings snapshot | Confirm current exact path/schema |
| `account.positions.read` | Positions GET | Day/net positions | Confirm current exact path/schema |
| `account.funds.read` | Funds/margin GET | Funds snapshot | Confirm current exact path/schema |
| `account.orders.read` | Order book GET | Existing orders | Confirm current exact path/schema |
| `account.trades.read` | Trade book GET | Executed trades | Confirm current exact path/schema |

The registry must include HTTP method, exact path, authentication headers, required account/data entitlement, rate-limit bucket, allowed parameters, schema version, idempotency semantics and test fixture. Registry entries are code-owned, not user-supplied.

A CI test must fail if any registered operation uses a prohibited write path or HTTP method. A second test should inspect the connector package imports and reject order-write SDK methods.

## 5. HTTP client requirements

- Fixed API base URL from trusted configuration; default official v2 host only.
- HTTPS certificate validation enabled.
- Explicit connect/read/total timeouts.
- Redirect policy: reject unexpected host redirects; never forward credentials across host boundaries.
- Bound response bytes and JSON nesting/size.
- Pydantic or equivalent strict schemas; tolerate documented optional fields but reject invalid required fields.
- Retry only safe read requests on transient network errors, 429 and eligible 5xx using bounded exponential backoff + jitter and Retry-After where documented.
- Do not retry non-idempotent requests; none should exist in this adapter.
- Per-bucket rate limiter from current Dhan docs/config.
- Concurrency and request batching constrained by published API limits.
- Circuit breaker after repeated failures; half-open probe with profile or an approved read.
- Capture request ID/correlation ID if supplied; never log tokens.
- Sanitize error payloads before storage or alerts.
- Use monotonic timers for latency measurement.

## 6. WebSocket feed requirements

WebSocket integration is separate from REST polling.

- Read the exact current Dhan feed docs before implementing connection URL, headers, subscription packet, reconnect and binary packet formats.
- Use only read subscriptions.
- Parse documented packet type and length before reading offsets.
- Reject invalid packet length, unknown packet type, invalid security ID, invalid price scale or unsupported segment.
- Preserve source timestamps and packet metadata.
- Bound number of subscriptions according to current docs.
- Implement heartbeat/idle detection only according to documented behavior.
- Reconnect with exponential backoff and jitter.
- On disconnect, mark affected subscriptions stale immediately.
- Re-establish subscriptions and validate first fresh update before marking healthy.
- Do not synthesize missing trades or bid/ask data.
- Keep REST snapshot reconciliation path where supported.
- No order-update WebSocket should be enabled unless it is a documented read-only subscription and necessary for existing account state; this is not a trade write API, but should be isolated and approved separately.

## 7. Canonical internal data contracts

### 7.1 Instrument

```json
{
  "instrument_id": "internal-uuid",
  "provider": "DHAN",
  "provider_security_id": "string",
  "exchange_segment": "provider-enum",
  "exchange": "NSE|BSE|MCX|OTHER",
  "symbol": "provider-symbol",
  "display_name": "string",
  "instrument_type": "EQUITY|INDEX|FUTURE|OPTION|COMMODITY|CURRENCY|OTHER",
  "expiry_date": null,
  "strike_price": null,
  "option_type": null,
  "lot_size": null,
  "tick_size": null,
  "valid_from": "timestamp",
  "valid_to": null,
  "master_version": "string"
}
```

Do not assume all instruments have expiry, strike, lot size or tick size. Validate units and decimal precision against official master data. Treat exchange segment values as provider-specific enums mapped to internal canonical enums.

### 7.2 Market observation

```json
{
  "observation_id": "uuid",
  "instrument_id": "uuid",
  "provider": "DHAN",
  "feed_type": "QUOTE|OHLC|DEPTH|TRADE|HISTORICAL",
  "event_time": null,
  "provider_time": null,
  "received_at": "UTC timestamp",
  "ingested_at": "UTC timestamp",
  "sequence": null,
  "price": null,
  "volume": null,
  "open_interest": null,
  "payload_schema_version": "string",
  "quality": "VALID|LATE|STALE|OUT_OF_ORDER|DUPLICATE|INVALID_SCHEMA|UNKNOWN_INSTRUMENT|PROVIDER_UNAVAILABLE"
}
```

Use typed tables for actual data; JSON example illustrates metadata only. Do not force a single generic float field for fields with different units/scales.

### 7.3 Account snapshot

```json
{
  "snapshot_id": "uuid",
  "broker_connection_id": "uuid",
  "account_ref_hash": "non-reversible internal pseudonymous identifier",
  "snapshot_type": "PROFILE|FUNDS|HOLDINGS|POSITIONS|ORDERS|TRADES",
  "provider_as_of": null,
  "fetched_at": "UTC timestamp",
  "schema_version": "string",
  "status": "COMPLETE|PARTIAL|FAILED",
  "payload_hash": "sha256"
}
```

Sensitive account payload fields must be normalized into protected tables, encrypted where appropriate and redacted from generic logs. Do not use an unhashed client ID as a dashboard identifier.

## 8. Data synchronization and reconciliation

### 8.1 Initial synchronization

1. Validate token/profile.
2. Read current documented instruments file and stage it.
3. Validate and publish instrument mapping version.
4. Fetch available account snapshot endpoints one by one.
5. Persist immutable snapshots with fetch time and source schema version.
6. Build current read models from complete snapshots.
7. Flag partial records and unknown mappings.
8. Report capability/entitlement gaps.

### 8.2 Scheduled synchronization

- Profile/token health: configurable probe interval that respects operational policy.
- Funds, holdings, positions, orders and trades: configurable conservative polling during relevant sessions; current docs/rates must be checked first.
- Historical market data: scheduled/on-demand jobs with checkpointing and bounded range.
- Quote snapshots: use WebSocket for real-time where supported; REST only for controlled snapshots.
- Avoid overlapping jobs for same endpoint/account.
- Use cursor or date range pagination only where documented.

### 8.3 Reconciliation rules

- Broker snapshots are authoritative evidence of broker-side state, but never silently overwrite an internal discrepancy without retaining both versions.
- A missing order in one response is not automatically interpreted as cancelled.
- Partial fills must be represented distinctly from complete fills.
- Keep unknown provider statuses as UNKNOWN and alert rather than coercing.
- Detect out-of-order and duplicate events.
- On mismatch, freeze affected account's future execution capability (future live subsystem) and require owner resolution.
- The current connector is read-only, so mismatch handling is alert + discrepancy record; no repair/mutation call is possible.

## 9. Rate limiting and retries

Use separate configured buckets aligned to the then-current Dhan documentation:
- non-trading/account reads
- data APIs
- quote APIs
- WebSocket subscriptions/connection quotas as documented

Do not copy a limit from a support FAQ without comparing the current API rate-limit reference. Store values in version-controlled config with source URL, checked date and review date.

Algorithm:
1. Acquire token from correct bucket.
2. If unavailable, enqueue or delay.
3. Respect Retry-After if present.
4. Retry transient failures with jitter and a finite ceiling.
5. On 401/403, mark credential/entitlement state and do not retry in a tight loop.
6. On schema validation failure, quarantine sample (redacted) and stop promoting that data type.
7. On circuit open, continue cached UI with explicit stale marker; do not label stale data live.

## 10. Operational and security events

Emit structured events:
- dhanhq.connection.started
- dhanhq.connection.validated
- dhanhq.connection.invalid
- dhanhq.token.expiring
- dhanhq.token.expired
- dhanhq.profile.read_succeeded
- dhanhq.profile.read_failed
- dhanhq.market_feed.connected
- dhanhq.market_feed.disconnected
- dhanhq.market_feed.stale
- dhanhq.market_feed.schema_rejected
- dhanhq.historical_job.started
- dhanhq.historical_job.completed
- dhanhq.historical_job.failed
- dhanhq.account_snapshot.completed
- dhanhq.account_snapshot.partial
- dhanhq.account_reconciliation.mismatch
- dhanhq.rate_limit.throttled
- dhanhq.circuit_breaker.opened

No event may include the access token, API secret, raw auth headers, PIN, OTP or TOTP seed.

## 11. Suggested module/package structure

This is a proposed structure; adapt to the repository after confirming the actual implementation stack:

```text
backend/
  app/
    main.py
    core/
      config.py
      security.py
      logging.py
      metrics.py
    modules/
      brokers/
        domain/
          models.py
          ports.py
          capabilities.py
        dhan/
          __init__.py
          auth.py
          client.py
          operation_registry.py
          schemas/
          market_feed.py
          historical.py
          account_reads.py
          instrument_master.py
          normalizers/
          errors.py
          health.py
      market_data/
        domain/
        ingestion/
        quality/
        storage/
      portfolio/
        read_models/
        reconciliation/
  tests/
    unit/brokers/dhan/
    contract/brokers/dhan/
    integration/brokers/dhan/
    fixtures/dhan/
```

Do not commit access tokens, real client details, account statements or private response fixtures. Synthetic fixtures must preserve documented schema structure without personal data.

## 12. Test strategy and acceptance criteria

### 12.1 Unit tests

- Access-token redaction in every log/error path.
- Auth header creation without exposure.
- Strict response schema validation.
- Segment/security-ID mapping.
- Decimal/price-scale preservation.
- Timestamp conversion.
- Unknown enum handling.
- Retry/backoff and Retry-After.
- Rate-limiter buckets.
- WebSocket packet lengths and malformed frames.
- Deduplication and out-of-order handling.
- Pseudonymous account identifier.
- Snapshot upsert without destructive overwrite.

### 12.2 Contract tests

Use redacted official-shaped fixtures and validate:
- Profile.
- Quotes/OHLC.
- Depth.
- Historical intraday/daily.
- Option chain if entitled.
- Holdings/positions/funds/order book/trade book where documented.

Record documentation URL and last-verified date for each fixture.

### 12.3 Integration tests

- Fake Dhan HTTP server returns valid/invalid/expired token responses.
- Simulate 401, 403, 429, 5xx, timeout, connection reset and malformed JSON.
- Simulate WebSocket disconnect, reconnect, duplicate packet, unknown packet type and delayed packet.
- Verify only allowlisted methods/paths can be called.
- Assert a prohibited broker mutation route is unavailable at the code/API/tool level.
- Verify no outbound request outside approved host allowlist.
- Verify token never appears in captured logs, traces or error responses.

### 12.4 Sandbox/live-account validation

Only with explicit owner initiation and account terms review:
- Validate profile endpoint.
- Fetch minimal permitted quote and history sample.
- Fetch account read snapshots.
- Confirm actual rate limit/entitlements.
- Confirm data freshness and clock assumptions.
- Never submit a broker order during this milestone.

### 12.5 Definition of done

- Profile validation works with valid and expired token cases.
- Secrets are vaulted and redacted.
- All implemented endpoint schemas have current official source links and contract fixtures.
- Market data and account snapshots are normalized and timestamped.
- Rate limiting and retry policy pass tests.
- WebSocket reconnect/quality handling passes tests if implemented.
- Connector only supports read operations.
- No order-write API, SDK method, route or agent tool is reachable.
- Observability dashboard and alerts exist.
- Operator runbook explains token replacement, entitlement failure and data-feed recovery.
- No live trading capability is claimed.

## 13. Implementation task breakdown

### D0 — Documentation freeze
- Capture current auth/profile/API base/headers/endpoint schemas from official docs.
- Confirm whether manually created token is the preferred initial owner workflow.
- Confirm Dhan Data API plan status and required market-data products.
- Record rate limits and market-feed subscription limits with checked date.
- Capture all endpoint contracts as sanitized fixtures.

### D1 — Connector skeleton
- Define BrokerReadPort protocol.
- Define Dhan adapter and closed operation registry.
- Create typed configuration and errors.
- Add fake HTTP transport and unit-test harness.
- Add secret-vault interface with local dev implementation.

### D2 — Authentication health
- Secure owner token provisioning.
- Vault storage and runtime fetch.
- Profile GET.
- Token status and sanitized health.
- Expiry and re-auth notification.

### D3 — Market-data REST reads
- Instrument master adapter.
- Quote/OHLC/depth snapshots where supported.
- Historical intraday/daily reads.
- Option chain reads if entitlement available.
- Contract tests and normalization.

### D4 — Live WebSocket
- Read-only WebSocket connection and subscriptions.
- Binary protocol parser based on current official docs.
- Reconnect, stale state and snapshot reconciliation.
- Subscription quotas and monitoring.

### D5 — Account read snapshots
- Holdings, positions, funds, order book and trade book reads where exact official endpoint is confirmed.
- Snapshots, reconciliation and owner discrepancy display.

### D6 — Operational readiness
- Dashboards/alerts, runbooks, token rotation procedure, restore test and integration test suite.

## 14. Developer guardrails

- Never use Dhan order-write APIs in this connector.
- Never expose Dhan SDK object to application services or agents.
- Never build a generic arbitrary-path broker proxy.
- Never use account secrets in test fixtures.
- Never assume a 200 HTTP response means schema or data is valid.
- Never retry a read with an expired token continuously.
- Never display cached market data as live.
- Never synthesize tick-level or bid/ask metrics absent source evidence.
- Never enable commercial multi-user connectivity using individual-account assumptions.
- Any future order-capable integration must be a separately reviewed package with explicit owner decision, regulatory review, risk control and separate approvals.

---

**End of Dhan read-only connector specification.**
