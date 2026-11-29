# ADR-004: Interrupt-Driven Human in the Loop for All External Writes

## Context
Marketplace platforms like Upwork strictly prohibit unapproved proposal spam and unauthorized automated bidding. Accidental auto-sends could deplete Connects budgets or lead to account suspension.

## Decision
We enforce a hard LangGraph `interrupt()` before any proposal draft is submitted, any client message is sent, or any Connects are spent. The approval payload carries the draft, verified evidence, risk score, and `dry_run` cost preview to the web UI.

## Consequences
- Guarantees 100% human oversight for all outward actions.
- Approvals survive server and worker restarts via Postgres persistence.
- Auto-skip of low-fit jobs is permitted in settings, but auto-send is strictly prohibited.
