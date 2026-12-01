# TradeForge AI

Personal-first Indian-market trading operating system, designed to evolve into a commercial SaaS platform after the personal V1 is proven.

## Current delivery scope

The initial release focuses on a private owner-operated environment with Dhan as the first broker connector. The first broker integration is **read-only**: authentication, market-data ingestion and portfolio/order-state reads only. Order placement, modification and cancellation are explicitly out of scope for this integration milestone.

## Architecture and implementation

- [Master Architecture Specification](docs/architecture/MASTER_ARCHITECTURE_SPECIFICATION.md)
- [Dhan Read-Only Connector Specification](docs/integrations/DHAN_READ_ONLY_CONNECTOR.md)
- [Initial Engineering Backlog](docs/implementation/INITIAL_ENGINEERING_BACKLOG.md)
- [D0–D2 Implementation Notes](docs/implementation/D0_D2_IMPLEMENTATION_NOTES.md)
- [Backend bootstrap and local setup](backend/README.md)

## Repository status

The repository now contains the first Python/FastAPI backend bootstrap, encrypted local credential vault, Dhan profile-validation client, synthetic tests and CI workflow. Ruff lint and pytest are passing on the current implementation branch. This is not yet a complete broker integration: market-data WebSocket, historical data, instruments and portfolio synchronization remain future tasks. A live Dhan profile check still requires the owner to provision a token locally.

## Safety boundary

- No live order placement in the initial Dhan connector.
- No broker secrets in source control, frontend bundles, logs or AI prompts.
- No AI agent may access broker credentials or call broker APIs directly.
- Market-data quality and broker state are timestamped and validated.
- Any future order-capable connector requires a separate approved design, regulatory review, risk-engine controls, owner approval and test gates.

## Planned initial implementation sequence

1. Architecture and domain contracts.
2. Secure owner authentication, configuration and encrypted secret handling.
3. Dhan read-only authentication and API client.
4. Instrument master, exchange calendar and market-data ingestion.
5. Broker portfolio/order/trade/funds read synchronization.
6. Observability, replayable fixtures and integration tests.
7. Charting, scanner, AI research and paper trading.
8. Separately governed live execution only after all release gates pass.

## Official integration references

- [DhanHQ API v2 documentation](https://dhanhq.co/docs/v2/)
- [DhanHQ authentication](https://dhanhq.co/docs/v2/authentication/)
- [DhanHQ API release notes](https://dhanhq.co/docs/v2/releases/)
- [DhanHQ market feed](https://dhanhq.co/docs/v2/marketfeed/)
- [DhanHQ historical data](https://dhanhq.co/docs/v2/historical-data/)
- [DhanHQ portfolio](https://dhanhq.co/docs/v2/portfolio/)

Broker capabilities, entitlements, limits and compliance requirements must be verified against current official documentation and the owner's Dhan account before implementation or activation.
