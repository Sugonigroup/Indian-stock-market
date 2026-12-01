# TradeForge AI — Initial Engineering Backlog

## Milestone D0 — Documentation and contract freeze
- [ ] Inspect and confirm repository runtime/tooling before selecting dependencies.
- [ ] Capture current Dhan authentication, profile, market-feed, historical-data, instrument-master and account-read contracts from official docs.
- [ ] Record the current Dhan API/data entitlements available on the owner's account.
- [ ] Capture current rate-limit and WebSocket subscription limits with source URL and review date.
- [ ] Create sanitized contract fixtures and endpoint-level capability matrix.

## Milestone D1 — Read-only connector foundation
- [ ] Define broker read-port interface and typed provider-neutral models.
- [ ] Implement Dhan adapter with closed operation registry.
- [ ] Implement fixed-host HTTP client, TLS validation, timeout, retries, circuit breaker and rate limiter.
- [ ] Implement secret-vault interface and non-production local secret provider.
- [ ] Add tests proving prohibited broker mutation operations cannot be invoked.

## Milestone D2 — Authentication and profile health
- [ ] Implement owner-only token provisioning endpoint and encrypted vault write.
- [ ] Implement connector-only secret retrieval.
- [ ] Implement Dhan profile validation.
- [ ] Implement sanitized token status, expiry metadata, audit and notifications.
- [ ] Test redaction against application logs, traces and exception messages.

## Milestone D3 — Market-data REST reads
- [ ] Implement instrument master ingestion from confirmed official source.
- [ ] Implement quote/OHLC reads where entitled.
- [ ] Implement historical intraday/daily reads where entitled.
- [ ] Implement option-chain and depth reads only after entitlement/schema verification.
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
