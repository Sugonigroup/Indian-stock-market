# TradeForge AI — Initial Engineering Backlog

## Milestone D0 — Repository and engineering baseline
- [x] Inspect repository and establish Python 3.12 backend foundation.
- [x] Add FastAPI entry point, configuration model and health endpoints.
- [x] Add dependency manifest, environment template and secret/local-data ignore rules.
- [x] Add backend CI workflow with lint and test stages.
- [x] Add Dockerfile and loopback-bound Compose deployment.
- [ ] Complete Dhan endpoint contract capture for all future read families (market data, history, instruments, portfolio).

## Milestone D1 — Read-only connector and secret foundation
- [x] Define a narrow Dhan read-only client with profile-only operation surface.
- [x] Add encrypted local token vault using AES-256-GCM.
- [x] Add owner CLI token provisioning with hidden input.
- [x] Add separate admin API key gate for the profile validation endpoint.
- [x] Add synthetic vault and Dhan profile tests.
- [ ] Add managed KMS/HSM vault integration and key rotation before production/SaaS.
- [ ] Expand closed read-operation registry only as each official endpoint contract is verified.

## Milestone D2 — Dhan authentication and profile health
- [x] Implement token loading from encrypted vault.
- [x] Implement official profile GET request and response validation.
- [x] Verify returned Dhan client ID matches configured account.
- [x] Sanitize status output and connector errors.
- [x] Add CLI and owner-only API profile validation.
- [ ] Run owner-initiated profile validation against the actual Dhan account after local provisioning.

## Milestone D3 — Market-data REST reads
- [ ] Instrument master adapter.
- [ ] Quote/OHLC reads where entitled.
- [ ] Historical intraday/daily reads where entitled.
- [ ] Option-chain and depth reads only after entitlement/schema verification.
- [ ] Normalize timestamps, prices, segment codes and quality flags.
- [ ] Add fixture-based contract and malformed-response tests.

## Milestone D4 — Live market-data WebSocket
- [ ] Implement read-only subscriptions from verified current protocol.
- [ ] Parse documented binary packet formats safely.
- [ ] Implement backoff, reconnect, stale transitions and monitoring.
- [ ] Validate subscription caps and feed entitlement.
- [ ] Add duplicate, out-of-order, truncated packet and unknown-type tests.

## Milestone D5 — Account read snapshots
- [ ] Implement holdings, positions, funds, order-book and trade-book reads only after endpoint contract verification.
- [ ] Persist immutable account snapshots and current read models.
- [ ] Implement reconciliation discrepancy detection.
- [ ] Build owner-facing broker health and discrepancy view.
- [ ] Validate partial fills and unknown broker status handling.

## Milestone D6 — Operational readiness
- [ ] Connector dashboard and health alerts.
- [ ] Token replacement/revocation runbook.
- [ ] Data entitlement and failure runbook.
- [ ] Backups and restore test.
- [ ] Integration test suite and security review.
- [ ] Update README and milestone acceptance evidence.

## Future, separate approval required
- [ ] Live order execution connector — **not authorized by this backlog**.
- [ ] Commercial SaaS partner integration — **not authorized by personal API credentials**.
- [ ] Customer/broker multi-tenancy, marketplace and billing — deferred.
