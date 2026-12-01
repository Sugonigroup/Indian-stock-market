# TradeForge AI — Master Architecture Specification

**Status:** Architecture baseline v1.0  
**Delivery target:** Personal-first V1; SaaS-compatible foundation  
**Repository:** `Sugonigroup/Indian-stock-market`  
**Branch:** `feat/tradeforge-master-architecture-dhan-readonly`  
**Date:** 2026-12-01

## 1. Executive summary

TradeForge AI is a personal-first Indian-market Trading Operating System. V1 is designed for one owner-operated environment, one Dhan account and a private cloud deployment. The design preserves modular boundaries for later multi-tenant SaaS, but commercial onboarding, billing, marketplace, copy trading and white-label features are deferred.

The immediate broker milestone is **Dhan read-only integration**: secure authentication, account/profile health, permitted portfolio/order/trade/funds reads, market-data ingestion and historical-data ingestion. It does not include order placement, modification, cancellation, position conversion or any other write-capable broker operation.

This is an architecture and delivery specification. It is not a claim that the platform or connector has already been implemented, tested, approved by Dhan, or authorized for regulated activity.

## 2. Product outcomes and scope

### 2.1 V1 outcomes

- One owner account protected by password and MFA.
- NSE, BSE, MCX and currency-market coverage only to the extent supported by the broker account, API products, instruments and data entitlements.
- Dhan as the first broker adapter.
- Market-data ingestion with source timestamps, receipt timestamps, quality state and replay support.
- Professional charting, scanner, options analytics and research views delivered progressively.
- AI-assisted market analysis and strategy research, isolated from broker credentials and execution.
- Strategy builder, backtesting, paper trading, journal, portfolio and risk analytics.
- Auditable security, data lineage, releases, backups and operational monitoring.

### 2.2 Explicit non-goals for initial connector milestone

- No order placement, modification, cancellation or other broker-side mutation.
- No broker passwords, PINs, TOTP seeds or access tokens in source control, frontend bundles, AI prompts, logs or browser storage.
- No AI agent with direct access to Dhan credentials or arbitrary HTTP/network access.
- No claim of true bid/ask footprint data unless the licensed feed contains the required trade-level aggressor-side data.
- No assumption that all market segments, depth levels, history periods, Greeks or expired contracts are included in the user's subscription.
- No commercial SaaS distribution until partner access, exchange/data rights, legal classification, security and operational requirements are reviewed.

## 3. Product decisions carried into architecture

The following decisions are the baseline and should not be re-opened without a recorded architecture decision record (ADR):

- Product: TradeForge AI.
- Personal owner use first; SaaS-ready modular boundaries.
- One Dhan account for initial integration.
- Markets: equity, futures, options, indices, MCX commodities and currency derivatives, subject to account/API entitlements.
- Styles: scalping, intraday, swing and positional.
- Trading capital planning reference: ₹5–10 lakh; this is not a configured risk limit.
- Concurrent positions preference: 4–6; risk engine must enforce actual configured constraints separately.
- Opportunity score threshold: 80/100; score is ranking, not probability of profit.
- New live orders require explicit owner approval.
- AI position-change and exit recommendations require owner approval.
- Live activation requires all safety gates, at least seven calendar days paper validation, all six pre-live tests, owner confirmation and MFA.
- Strategy stop: block new strategy entries and request cancellation of outstanding pending orders; existing positions remain open.
- Existing-position protection after strategy stop: AI recommends protective changes/exits; owner approves.
- Broker/API disconnection: freeze new execution activity; reconnect and reconcile before resume.
- Reconciliation mismatch: freeze affected account and require owner resolution.
- Stale/missing market data: block the affected instruments, not automatically all unrelated instruments.
- Freshness thresholds are owner-configured per relevant segment/instrument/strategy/timeframe/feed.
- Session workflows are configurable.
- Signals initially ranked by highest score; display score evidence and risk context.
- Agent conflict: structured debate and owner escalation; Risk Agent veto is independent.
- Institutional evidence-rich recommendation reports.
- Strategy experiments may auto-update in research/sandbox; production execution logic and risk controls remain immutable absent owner-approved promotion.
- Underperforming strategy: pause new entries on configured breach, investigate and recommend; do not silently optimize production.
- Continuous autonomous research in isolated sandbox.
- Priority resource scheduling protects risk, broker and market data ahead of research.
- AI-provider outage: approved fallback and degraded mode; deterministic controls continue.
- Unreliable output: validate evidence and suppress unreliable recommendations.
- Owner-defined capital boundaries; AI recommends allocation changes but cannot exceed limits.
- Configurable loss/cooldown rules; independent hard risk limits.
- Deep post-market research; overnight monitoring and alerts without discretionary automatic exits.
- Event-aware risk controls.
- Official exchange calendars are primary schedule source; broker status checked separately.
- Tiered storage: PostgreSQL, time-series layer/partitioning, compressed object archive.
- Password + MFA.
- Encrypted broker secrets vault.
- Private network with restricted gateway.
- Automated 3-2-1 backups and restore tests.
- Full-stack observability.
- Gated CI/CD with owner-approved production release.
- Complete core V1, delivered in milestones.

### 3.1 Decision conflict requiring formal closure before live enablement

An earlier risk decision requested a global kill switch. A later activation answer selected a strategy-level kill switch only. The implementation should provision both controls, with global emergency stop able to block all new live order capability. This is a recommended safety reconciliation and must be captured as an explicit owner-approved ADR before live execution is designed or enabled. The read-only connector is unaffected.

## 4. Architecture principles

1. **Read-only by construction for current broker adapter.** Do not rely on UI flags or agent instructions to prevent writes. The Dhan read-only adapter's allowed operation registry contains only read methods. It does not import or expose order mutation methods.
2. **Broker boundary.** Broker-specific schemas and codes terminate in the Dhan adapter and are translated into canonical internal domain models.
3. **Data provenance.** Every observation carries source, exchange/instrument identity, exchange event time if supplied, source timestamp if supplied, local receive time, ingestion time and quality metadata.
4. **Risk independence.** Future execution uses deterministic, separately testable risk controls; an LLM is never the sole enforcement mechanism.
5. **Least privilege.** Frontend and AI research processes cannot retrieve broker secrets. Only the connector process receives short-lived credential access.
6. **Fail closed for uncertain state.** Stale data, invalid identity mapping, missing required entitlement, connector errors and uncertain reconciliation prevent affected downstream use.
7. **Replayability.** Raw normalized events and deterministic fixtures support reproducible parsing and incident analysis, subject to data licensing and retention rights.
8. **Modular monolith initially.** Logical modules, explicit interfaces and independent worker processes within a single private deployment; no premature distributed-microservice estate.
9. **Portability.** Configuration, database and storage interfaces should permit future dedicated tenant deployments without making SaaS a V1 dependency.
10. **Evidence over opaque scores.** AI outputs include evidence, timestamp, source, assumptions, limitations and model version.

## 5. Logical component model

### 5.1 Web client

- React + TypeScript desktop-first responsive web/PWA (technology recommendation, not yet codebase-verified).
- Dashboard, charts, scanners, options, AI research, strategy lab, portfolio, journal, broker health and admin settings.
- Browser communicates only with application API and authorized WebSocket channels.
- No Dhan access token in browser.
- No direct browser-to-Dhan API calls.

### 5.2 API and identity gateway

Responsibilities:
- Owner authentication and MFA.
- Session lifecycle, CSRF protection, rate limiting and secure cookies.
- Request authorization and schema validation.
- API versioning.
- WebSocket authentication and topic authorization.
- Audit events for security-sensitive operations.
- No broker credential disclosure.

### 5.3 Domain modules

- Identity and access.
- Broker connections and credential references.
- Instrument master and exchange calendars.
- Market data and historical data.
- Portfolio snapshots and broker activity.
- Chart aggregation and indicator computation.
- Scanner and watchlists.
- Options analytics.
- AI orchestration and evidence store.
- Strategy registry, sandbox and backtesting.
- Paper execution.
- Risk policies and simulated risk analytics.
- Journal and performance.
- Notifications.
- Compliance and audit.
- Operations and observability.

### 5.4 Dhan read-only connector

The connector is a dedicated adapter process/module with:
- Authentication/token lifecycle interface.
- HTTP client for documented read endpoints.
- WebSocket client for supported live market data and/or order-update feeds only where read access is documented and authorized.
- Instrument/security-ID mapping.
- Rate limiter and bounded concurrency.
- Retry/backoff with jitter for transient failures.
- Schema validation, response normalization and source timestamps.
- No mutation API functions or generic arbitrary endpoint proxy.
- Health, entitlement and capability reporting.

### 5.5 AI orchestration

Twelve planned agents:
1. Market Intelligence
2. Technical Analyst
3. SMC Analyst
4. Options Analyst
5. Quant Researcher
6. News Analyst
7. Risk Manager
8. Portfolio Analyst
9. Execution Assistant
10. Journal Analyst
11. Strategy Optimizer
12. Research Analyst

In read-only V1, Execution Assistant is a research/ticket-preparation role only; it cannot submit broker orders. The AI gateway owns model routing, schema validation, budgets, prompt-injection defenses, permission checks, tool allowlists, evidence references and audit. Agent tools expose read-only domain queries, not broker HTTP clients.

## 6. Proposed deployment architecture

Initial deployment: private cloud, one primary compute node plus tested recovery/standby plan. The connector, API, workers and data stores are isolated by process/container and private network policy.

Suggested containers/processes:
- web
- api
- connector-dhan-readonly
- market-data-worker
- historical-ingestion-worker
- scheduler
- ai-gateway
- research-worker
- paper-engine
- PostgreSQL
- Redis
- metrics/logging collector
- backup agent

GPU inference/training is rented cloud compute. Treat it as an external, untrusted workload boundary: outbound-only, scoped request payloads, no broker credentials, no direct database access. Core data ingestion, broker health checks and deterministic risk monitoring must not depend on GPU availability.

Do not publish PostgreSQL, Redis, internal worker ports, admin endpoints or connector management endpoints on public interfaces. Expose only HTTPS gateway, with VPN/secure tunnel for administration.

## 7. Technology baseline (provisional)

These are proposed choices; inspect repository history and existing code before installing or migrating frameworks.

| Layer | Candidate |
|---|---|
| Frontend | React + TypeScript |
| UI | Tailwind CSS and accessible component library |
| Charts | TradingView Lightweight Charts initially; verify license for commercial use |
| API | Python + FastAPI |
| Data validation | Pydantic |
| Transactional DB | PostgreSQL |
| Time-series | PostgreSQL partitioning initially or TimescaleDB after compatibility/license review |
| Cache/queues | Redis |
| Background processing | Python workers |
| Realtime | WebSocket |
| AI orchestration | Central Python gateway with declarative tool registry |
| Research sandbox | Isolated Python worker/container |
| Object archive | Encrypted S3-compatible storage |
| Deployment | Docker Compose initially |
| Observability | Prometheus, Grafana, structured logs and traces |
| CI/CD | GitHub Actions with staged promotion |

## 8. Core data domains

Use UUID primary identifiers internally. Broker identifiers such as Dhan client ID, security ID, exchange segment and order IDs are external reference fields, not internal primary keys.

### 8.1 Identity and configuration

- owner_users
- auth_factors
- sessions
- registered_devices
- security_events
- app_settings
- feature_flags
- encrypted_secret_references (references only; no plaintext secret columns)

### 8.2 Broker and instruments

- broker_connections
- broker_capabilities
- broker_token_metadata (expiry/status only; secret is in vault)
- connector_health_events
- exchange_segments
- instruments
- instrument_identifier_mappings
- instrument_master_imports
- exchange_calendars
- exchange_sessions

### 8.3 Market data

- market_observations
- quote_snapshots
- ohlcv_bars
- market_depth_snapshots (only if entitlement/format allows)
- option_chain_snapshots
- open_interest_observations
- data_quality_events
- feed_health
- historical_ingestion_jobs
- market_data_source_entitlements

Each market record should identify the instrument mapping version and source. Store exchange timestamps in UTC plus explicit original timezone/offset metadata where available; render Asia/Kolkata at the UI layer. Preserve source precision and avoid inventing missing timestamps.

### 8.4 Broker account read models

- broker_account_snapshots
- broker_fund_snapshots
- broker_holding_snapshots
- broker_position_snapshots
- broker_order_snapshots
- broker_trade_snapshots
- broker_reconciliation_runs
- broker_reconciliation_discrepancies

These are snapshots/read models, not instructions to mutate the broker.

### 8.5 Research and trading simulation

- watchlists
- scanner_definitions
- scanner_runs
- signal_candidates
- signal_evidence
- agent_runs
- agent_findings
- agent_debates
- strategy_definitions
- strategy_versions
- backtest_runs
- validation_runs
- paper_orders
- paper_fills
- paper_positions
- journal_entries
- journal_attachments
- performance_metrics

### 8.6 Governance

- risk_policy_versions
- risk_limit_values
- approval_requests
- approval_decisions
- live_activation_checklists (future, locked)
- kill_switch_events (future, locked)
- audit_events
- release_records
- backup_verification_runs

Do not build live trading tables as a shortcut to enable broker writes. A future live-execution ADR and threat model are required.

## 9. Market-data ingestion and quality pipeline

1. Retrieve instrument metadata from approved source and persist the exact source file/version, retrieval time and checksum.
2. Parse records into staging tables; reject malformed rows and unknown enum values.
3. Match broker security IDs using exchange segment + security ID + validity interval; never infer from symbol string alone.
4. Persist raw payload references only when legal/licensing terms allow.
5. Normalize ticks, quotes, bars and option-chain observations into canonical schemas.
6. Record event/source/receive/ingestion timestamps and clock skew.
7. Validate price/quantity types, segment, instrument validity, duplicate event IDs where available and out-of-order events.
8. Emit quality state: VALID, LATE, STALE, OUT_OF_ORDER, DUPLICATE, GAP_SUSPECTED, INVALID_SCHEMA, UNKNOWN_INSTRUMENT or PROVIDER_UNAVAILABLE.
9. Publish valid events to downstream charts/scanners; retain invalid events in quarantine for diagnosis, not actionable use.
10. Aggregate bars from source candles or trades only with documented semantics. Do not fabricate bid/ask delta, footprint or trade aggressor side from OHLCV.

Freshness thresholds are owner-configured. No default threshold should silently authorize live use. Read-only displays may show stale data with visible warning; future execution must block affected instruments when configured thresholds fail.

## 10. Broker account synchronization

For each read endpoint:
- Fetch using connector-specific method.
- Validate response schema.
- Normalize broker IDs and timestamps.
- Store source snapshot and fetch time.
- Upsert current read model without deleting previous snapshots.
- Run reconciliation against preceding snapshot.
- Mark unknown/partial/inconsistent states for owner review.
- Do not assume a missing record means a cancellation or closed position without a documented authoritative status transition.

Initial polling is configurable and conservative. WebSocket/postback feeds should be treated as event hints until corroborated by authoritative read queries. Implement idempotent event ingestion and deduplication.

## 11. API boundaries

Internal API examples (names are proposed; final route contract must be written before coding):

- GET /api/v1/health
- GET /api/v1/broker-connections
- POST /api/v1/broker-connections/dhan/validate (server-side validation only; secrets never returned)
- GET /api/v1/broker-connections/dhan/status
- POST /api/v1/market-data/ingestion-jobs
- GET /api/v1/instruments
- GET /api/v1/market-data/quotes
- GET /api/v1/market-data/bars
- GET /api/v1/portfolio/snapshots
- GET /api/v1/broker/orders
- GET /api/v1/broker/trades
- GET /api/v1/broker/holdings
- GET /api/v1/broker/positions
- GET /api/v1/broker/funds
- GET /api/v1/operations/data-quality

All endpoints must enforce owner authentication, authorization, input validation, pagination, rate limiting, audit where appropriate and redaction. Do not create any broker proxy endpoint that accepts arbitrary HTTP method/path/body from a client or AI agent.

## 12. Security architecture

- Password hashing with current industry-standard adaptive password hashing.
- MFA enrollment/recovery with protected secrets.
- Secure, HttpOnly, SameSite cookies; CSRF protection on state-changing internal routes.
- TLS externally and private service-to-service network controls.
- Secret vault with envelope encryption; KMS-managed key separation where feasible.
- Only connector service has runtime permission to read Dhan token secret.
- No token in exception strings, metrics labels, tracing attributes, request dumps or logs.
- Strict outbound network allowlist for connector process.
- Pinned and reviewed dependencies, SAST, dependency and container scanning.
- Database least privilege and separate migration/runtime roles.
- Immutable/tamper-evident audit trail with retention and backups.
- Restore drills and incident-response playbooks.
- Admin access only over VPN/secure tunnel.
- GPU/model providers receive only the minimum data required; redact client IDs and sensitive account details.
- No arbitrary code/network/database access from strategy sandbox.
- Security review before any external customer or live-execution rollout.

## 13. Observability and reliability

Monitor:
- API availability, latency and errors.
- Connector authentication validity, HTTP status distribution and API latency.
- WebSocket connection state, reconnects, message rate and lag.
- Data freshness and quality by segment/instrument.
- Ingestion lag, queue depth and failed jobs.
- Account snapshot age and reconciliation mismatches.
- DB connections, slow queries, storage and WAL/archive lag.
- Worker health and job retries.
- AI model availability, fallback, quality rejection and cost.
- GPU budget and resource saturation.
- Backup completion and restore verification.

Alert severities:
- P0: credential exposure, unauthorized action, data corruption, risk control failure.
- P1: broker authentication failure, widespread market-data failure, reconciliation mismatch, database unavailable.
- P2: delayed feed or worker degradation affecting subset.
- P3: non-critical research/reporting delay.

The previous 99.9% availability and four-hour DR values are objectives, not achieved guarantees. Set explicit RPO/RTO after infrastructure tests.

## 14. Backup and retention

- Automated 3-2-1 copies with encrypted off-site copy.
- PostgreSQL WAL archiving and point-in-time recovery.
- Daily full/incremental strategy chosen after backup-volume tests.
- Encrypted object archive and checksums.
- Scheduled restore tests with recorded outcomes.
- Personal trading records: indefinite subject to law and storage policy.
- Candles: indefinite only where data license permits.
- Options history: target five years only where source entitlement permits.
- Tick data: retain only the legally licensed and technically available data.
- Maintain per-dataset retention and deletion policy.

## 15. AI governance and safety

AI agents operate through allowlisted internal research tools. They never hold broker tokens, directly call Dhan endpoints or alter live risk limits. Every finding must include:
- Instrument identity and mapping version.
- Data source and as-of timestamp.
- Strategy/model version.
- Evidence references.
- Assumptions and uncertainty.
- Opportunity score components.
- Clear invalidation conditions.

Opportunity score >=80 is a ranking threshold, not a probability of profit. Missing or stale critical evidence suppresses the recommendation or marks it non-actionable.

Agent disagreements use structured debate. Material unresolved disagreement escalates to owner; independent deterministic risk controls have veto authority.

Continuous strategy discovery runs only in isolated research environment. Automatic strategy updates apply to research/experimental versions. Production strategy changes require owner approval, versioned validation and a separate promotion record.

## 16. Live trading future gate (not part of Dhan read-only milestone)

Before any order-capable connector:
- Confirm intended use and regulatory classification with qualified Indian securities counsel and broker compliance.
- Verify current SEBI/exchange circulars, broker API terms and static-IP requirements.
- Verify account entitlements, algo registration/tagging and order limits as applicable.
- Create separate live-execution ADR and threat model.
- Implement deterministic pre-trade risk engine and account/strategy limits.
- Add explicit per-new-order owner approval.
- Ensure order API methods are not available to the read-only connector.
- Test market-data staleness, timeouts, duplicate submission prevention, partial fills, broker outage, mismatch freeze and kill switches.
- Pass all six pre-live test categories: broker authentication/reconciliation; risk/margin/SL; order lifecycle and failure handling; data quality; kill switch/recovery/duplicate prevention; audit/security.
- Complete at least seven calendar days paper validation; duration alone is insufficient.
- Configure per-trade loss, daily loss and capital deployment values.
- Obtain owner confirmation with MFA and fresh authenticated session.
- Reconcile the global-vs-strategy kill-switch decision in an ADR.
- Owner approves production deployment.
- Do not unlock automatically based on profitability or a model score.

## 17. Proposed milestones and exit criteria

### M0 — Repository and engineering baseline
- Confirm repository is still documentation-only.
- Add backend/frontend project skeleton only after architecture approval.
- Add formatting, type checking, linting, test and security workflows.
- Create environment sample with placeholders only.

Exit: clean baseline CI and no secrets.

### M1 — Dhan read-only connector
- Credential vault interface.
- Token health/profile validation.
- Typed HTTP client.
- Market data read APIs and WebSocket.
- Historical data.
- Account portfolio/orders/trades/holdings/positions/funds reads where current official docs and entitlements permit.
- Instrument master adapter.
- Rate limits, retries, metrics and fixture tests.

Exit: read-only connector tests pass; attempts to call unapproved write operations are structurally impossible.

### M2 — Market data core
- Normalization, quality, time-series persistence, replay.
Exit: schema/quality tests pass and UI can distinguish stale/invalid data.

### M3 — Terminal, scanner and options
- Charting and analytics.
Exit: deterministic calculations validated against known fixtures.

### M4 — AI research and strategy lab
- Agent orchestration, evidence, debate, sandbox and backtests.
Exit: reproducible and auditable outputs.

### M5 — Paper trading and journal
- Simulator, costs, reconciliation and reports.
Exit: deterministic replay tests and correct P&L accounting.

### M6 — Live readiness review
- Separate future design and compliance gate.
Exit: no live activation without every approval and test.

## 18. Definition of done for every feature

- Requirement and owner decision linked.
- API/schema documented.
- Tests: unit, integration and failure-path where relevant.
- Permissions and audit reviewed.
- Secrets and sensitive data redacted.
- Metrics and alerts added.
- Migration and rollback plan written.
- User-visible status and failure state defined.
- Documentation updated.
- CI and security checks pass.
- No unapproved scope expansion.

## 19. Architecture decision records to create

1. ADR-001: modular monolith and single-node deployment.
2. ADR-002: Dhan read-only connector and explicit operation allowlist.
3. ADR-003: canonical instrument identity and mapping validity.
4. ADR-004: timestamp/timezone and data-quality semantics.
5. ADR-005: credential vault and token lifecycle.
6. ADR-006: market-data entitlement and retention matrix.
7. ADR-007: market-data storage and partitioning choice.
8. ADR-008: independent risk engine and global/strategy kill switches.
9. ADR-009: AI tool gateway and sandbox isolation.
10. ADR-010: production promotion and release approvals.

## 20. Current known risks and open verification items

- Dhan docs and entitlements can change; freeze exact endpoint schemas/rate limits at implementation time.
- Dhan Data API may require separate subscription/entitlement; check account status.
- Personal API access and partner-platform access are distinct. Commercial SaaS requires separate partner and regulatory review.
- Instrument master availability and redistribution rights must be checked.
- Data retention and derived-data display rights must be confirmed.
- True trade-level bid/ask footprint capability must be demonstrated, not inferred from depth snapshots.
- Exchange calendars need official source and update procedure.
- SEBI/exchange/broker algo framework and requirements must be checked against current official materials and legal advice before future live execution.
- Single-server infrastructure is a single point of failure despite off-site backups; verify restoration and recovery objectives.

## 21. Official references

- [DhanHQ API v2 documentation](https://docs.dhanhq.co/api/v2/)
- [DhanHQ authentication](https://docs.dhanhq.co/api/v2/authentication/)
- [DhanHQ API releases](https://docs.dhanhq.co/api/v2/releases/)
- [DhanHQ live market feed](https://docs.dhanhq.co/api/v2/marketfeed/)
- [DhanHQ historical data](https://docs.dhanhq.co/api/v2/historical-data/)
- [DhanHQ portfolio API](https://docs.dhanhq.co/api/v2/portfolio/)
- [DhanHQ rate limits](https://docs.dhanhq.co/api/v2/rate-limits/)

Endpoint payloads and limits must be revalidated from the current official API reference during coding. Where an endpoint's exact contract is not confirmed, the connector must leave it unimplemented rather than guessing.

---

**End of specification.**
