# D3 — Dhan Market Data REST Foundation

**Repository:** `Sugonigroup/Indian-stock-market`  
**Milestone:** D3, REST market-data foundation  
**Safety mode:** read-only; no order, portfolio mutation or agent execution tools

## Implemented scope

- Separate `DhanMarketDataClient`; D2 profile client remains unchanged.
- Fixed official HTTPS Dhan v2 host, fixed allowlisted paths and bounded timeouts.
- Read operations: quote snapshot, OHLC snapshot, intraday history and daily history.
- Segment/security-ID validation, duplicate rejection, request batch cap and historical date-range guard.
- Response-size guard, sanitized transport/auth/rate-limit/protocol failures.
- Owner-supplied official instrument-master CSV parser with source SHA-256, required-column checks, duplicate identity detection, decimal preservation and no automatic URL fetch.
- Typed quote/candle normalizers preserve decimal precision, provider timestamps, receive timestamps and stale/unknown-time quality flags.
- Synthetic contract tests only. No actual Dhan token or personal account data in tests.

## Endpoint contract references

- Market-data overview and quote family: https://docs.dhanhq.co/api/v2/
- Quote/OHLC schema: https://docs.dhanhq.co/api/v2/guides/cas-live-feed
- Historical daily/intraday API family: https://dhanhq.co/docs/v1/historical-data/ (legacy public page; endpoint and field names must be re-confirmed against the currently served v2 contract before production use)
- Option-chain guide: https://docs.dhanhq.co/api/v2/option-chain/get-option-chain

Dhan documents market quote and OHLC as POST read operations and historical charts as POST read operations. POST is used because the provider's request payload is JSON; these are data retrieval operations, not state-changing operations.

## Deliberate limitations

1. The Dhan documentation site currently exposes the quote/OHLC and historical page content inconsistently to automated extraction. Daily/intraday chart contracts in this implementation are based on the published Dhan historical reference and must be checked against current v2 schemas before production.
2. Instrument master is imported from an operator-downloaded official Dhan CSV. Automatic download, schema-version mapping and publication to persistent storage are not implemented yet. Column names can vary by master version; validate against the exact downloaded file before activation.
3. Option-chain API is intentionally not implemented until the current exact request/response contract and entitlement behavior are frozen. Calling the method returns NotImplementedError.
4. No WebSocket feed, binary packet parser, persistence, time-series database, scheduling, retry/backoff, rate limiter or circuit breaker in this phase.
5. API quote/history routes currently return provider JSON; typed normalizers are available as a domain layer but are not yet wired into those routes or a persisted read model.
6. No live account test has been run. Tests use mocked HTTP and synthetic CSV fixtures.

## Operator safety

Never paste a Dhan token into ChatGPT, GitHub issues, commits, fixtures or logs. Provision it only in the local encrypted vault using the existing hidden CLI prompt. D3 does not need the owner to disclose the token. Do not treat a successful mocked test as confirmation of the account's data subscription or API entitlements.

## Exit criteria for D3 completion

- Current v2 endpoint contracts and entitlement/rate-limit buckets verified against official docs.
- Instrument master schema/version mapping validated on a local official file.
- Wire typed quote/OHLC/history normalizers into API read models and verify provider timestamp fields against live contract fixtures.
- Persistent market-data storage and idempotent ingestion.
- Contract tests for valid, malformed, stale and provider-error responses.
- Explicitly read-only operation registry and CI guard that rejects broker mutation methods.
- Separate approved work item for WebSocket feed; no agent access until market data is trustworthy and observable.
