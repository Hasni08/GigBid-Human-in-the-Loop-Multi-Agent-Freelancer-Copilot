# GigBid Architecture

**Scope**: offline GigSim demo (local FastAPI + React + MCP stdio servers). No hosted deployment.

## 1. Invariant

Nothing reaches a marketplace or client until the freelancer approves it. The bid graph pauses at a
LangGraph `interrupt()`; the approval panel previews the Connects cost with `dry_run=True`; writes
carry an idempotency key and a repeated key is a no-op.

## 2. Bid graph

Hand-written in `agent/graphs/bid_graph.py` (`StateGraph`, not a prebuilt supervisor):

```
START → scout ─┬→ job_analyst ─┐
               ├→ risk_assessor ┼→ bid_decision ─┬→ pricing → writer → verifier → critic
               └→ fit_matcher ──┘                 └→ END (skip)
critic ─┬→ writer (revise, max 2 loops)
        └→ compliance → approval(interrupt) ─┬→ submit → END
                                             └→ END (reject)
```

- The three analysis nodes share the same `scout` fan-out and merge at `bid_decision` using
  `operator.add` reducers on node history.
- `bid_decision` bids only when fit ≥ 0.35 and risk ≤ 0.40 (values from `agent/config.yaml`).
- `writer` receives only evidence items and the style rules; `verifier` strips/rejects unsupported
  sentences; `critic` is bounded by `max_critic_loops=2`; `compliance` masks contact details and
  blocks guarantees.
- Checkpoints use `SqliteSaver` at `data/processed/checkpoints/gigbid.sqlite` with a serializer that
  allows the Pydantic hand-offs. The approval payload and submission result are persisted in
  `apps/api/store.py` so a restarted API can resume.

## 3. Conversation path

`agent/graphs/conversation_graph.py` is a small deterministic workflow (not a second `StateGraph`):
it classifies intent, drafts a reply, proposes workspace slots, and returns
`status="awaiting_approval"`. The Messages screen sends only after the user clicks **Approve & send**,
using an idempotency key derived from the conversation and message text.

## 4. Tool layer

Three MCP stdio servers (`mcp_servers/*/server.py`) expose the portfolio (read-only), marketplace
(read/write + dry run + idempotency), and workspace (calendar/email mocks) tools. They are registered
in `.mcp.json` and contract-tested over the real protocol. The API imports the same functions
in-process for latency and offline reliability, so killing the server process does not break the
demo API; state that limitation honestly during the viva.

## 5. State, traces, memory

- **State**: `BidGraphState` for one job thread; `ConversationGraphState` for one conversation.
- **Run traces**: `data/processed/ui_state/runs.json` stores node history, decision, status, measured
  wall-clock latency (from the API request), `tokens_used=0` and `execution="local_deterministic"`.
  There is no LLM call, no token cost, and no LangSmith trace id in the offline build.
- **Memory**: `data/processed/memory/style_memory.json` (policy + edit-promoted rules) and
  `outcome_memory.json` (category tactics). Promotion is explicit; raw model/tool output never enters
  memory directly. See `docs/EXTENSION.md`.

## 6. UI and API

FastAPI routers: auth, jobs, proposals, approvals, messages, runs, analytics, settings, portfolio,
stream. The React/Vite studio is served from `apps/web/dist` by the API at `/`; `/api/stream/run/{job_id}`
replays the persisted node history as SSE. Analytics are derived from the local pipeline/run stores
and labelled `local_pipeline_and_run_store`, not a production measurement.

## 7. Known gaps

- No worker/Redis scheduling; `worker/` is a stub.
- Live Upwork adapter is a stub behind `MarketplacePort`.
- No Postgres, OAuth token store, hosted URL, LangSmith/Langfuse traces, or public MCP package.
- No controlled A/B or tool-granularity experiment; claims are limited to `evals/results/*.json`.