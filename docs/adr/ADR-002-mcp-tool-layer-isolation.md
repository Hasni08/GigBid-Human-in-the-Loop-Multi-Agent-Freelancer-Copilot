# ADR-002: Model Context Protocol (MCP) as the Exclusive Tool Layer

## Context
Agents in GigBid must interact with local portfolios, simulated marketplaces, live platforms, and workspaces. Calling databases or APIs directly couples agent logic to implementation details and creates security risks.

## Decision
All external capabilities are strictly exposed as MCP servers (`portfolio`, `marketplace`, `workspace`). Every tool defines strict Pydantic schemas, declared output models, and annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`).

## Consequences
- The Portfolio server is decoupled and can be plugged directly into Claude Desktop or Cursor.
- The same marketplace port connects transparently to GigSim and live Upwork via config switching.
