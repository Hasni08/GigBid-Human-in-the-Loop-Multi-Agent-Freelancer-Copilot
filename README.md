# GigBid · Multi-Agent Freelancer Copilot

GigBid analyses scouted jobs, skips scams and poor fits, retrieves portfolio evidence, drafts a
grounded proposal, verifies every claim, and then **stops at a human-approval interrupt** before
anything is submitted or sent. It ships as a FastAPI backend, a React/TypeScript studio, three real
MCP stdio servers, a hand-written LangGraph bid graph, and an offline evaluation harness.

This repository is the local, offline demo used for the AI-4016 viva. Everything below was measured
on this machine; no live Upwork account is connected. A single-container deployment is included in
`Dockerfile`, with an optional Render blueprint in `render.yaml`.

---

## What is implemented

| Area | Implementation |
| :--- | :--- |
| Bid graph | Hand-written `StateGraph` in `agent/graphs/bid_graph.py`: scout → parallel analyst / risk / fit → decision → pricing → writer → verifier → critic (bounded at 2 loops) → compliance → `interrupt()` approval → submit/end |
| Persistence | `SqliteSaver` checkpoints at `data/processed/checkpoints/gigbid.sqlite`; a killed API resumes the same thread and submits exactly once |
| MCP servers | Real MCP stdio servers in `mcp_servers/{portfolio,marketplace,workspace}/server.py` with tool annotations; registered in `.mcp.json` |
| Marketplace port | `agent/marketplace_port.py` with a GigSim adapter; writes carry idempotency keys and `dry_run` Connects previews |
| RAG | V0 pseudo-dense, V1 requirement decomposition, V2 BM25 + dense RRF (shipped), V3 rerank, V8 corrective loop; claim verification strips unsupported sentences |
| Guardrails | Injection quarantine, scam/unpaid-work detection, compliance guard, PII masking in the draft, human approval for every external action |
| UI | Login, inbox with real portfolio-fit ranking, requirement→evidence hover matrix, proposal studio with edit/reject/approve, pipeline board, messages, run viewer, analytics, settings/memory |
| Tests | 5 pytest tests (unit hand-offs + real MCP protocol contracts) and 8 Playwright journeys |

---

## Architecture

```mermaid
flowchart LR
    FEED["Scouted job feed"] --> SCOUT["Scout"]
    SCOUT --> ANALYST["Job Analyst"]
    SCOUT --> RISK["Risk Assessor\n(scam + injection)"]
    SCOUT --> FIT["Fit Matcher\n(portfolio RAG)"]
    ANALYST --> DECIDE{"Bid / skip\nfit ≥ 0.35, risk ≤ 0.40"}
    RISK --> DECIDE
    FIT --> DECIDE
    DECIDE -- skip --> END1["End with reason"]
    DECIDE -- bid --> PRICE["Pricing Strategist"]
    PRICE --> WRITER["Proposal Writer"]
    WRITER --> VERIFY["Claim Verifier"]
    VERIFY --> CRITIC{"Critic\nmax 2 loops"}
    CRITIC -- revise --> WRITER
    CRITIC -- pass --> COMPLY["Compliance Guard"]
    COMPLY --> APPROVAL{"LangGraph interrupt()\nhuman approval"}
    APPROVAL -- approve --> SUBMIT["Marketplace submit\n(idempotent)"]
    APPROVAL -- reject --> END2["End, no Connects spent"]
```

External actions are never automated. The draft tool previews the Connects cost; `submit_proposal`
and `send_message` require an approval in the studio and are keyed by a content hash.

---

## Measured results

All numbers below come from files in `evals/results/` and were regenerated on 2026-11-28.
Retrieval is evaluated on 51 high-fit development jobs (17 per persona, stratified); decision
metrics on 600 synthetic jobs.
These are deterministic local runs, so there are **no LLM tokens and no API cost** to report.

### RAG variants (`evals/results/rag_eval_results.json`)

| Variant | Evidence Recall@5 | nDCG@10 | Mean latency |
| :--- | ---: | ---: | ---: |
| V0 naive dense | 0.608 | 0.728 | 3.82 ms |
| V1 requirement decomposition | 0.500 | 0.602 | 3.56 ms |
| **V2 hybrid BM25 + dense (RRF, shipped)** | **0.716** | **0.819** | **4.97 ms** |
| V3 cross-encoder rerank | 0.797 | 0.845 | 5.45 ms |
| V8 corrective self-RAG | 0.797 | 0.845 | 5.81 ms |

V2 is +10.8 points Recall@5 over V0. V3/V8 retrieve more evidence on this sample, but the local
rerank cost is not representative of a hosted model and there is no real client population to show a
reply-rate gain, so V2 remains the default. V1 underperforms V0 on this corpus; that negative result
is kept.

By persona (V2 Recall@5): AI/ML 0.686, data analyst 0.794, full-stack 0.667. Detailed per-persona
values for every variant are in the `by_persona` block of `evals/results/rag_eval_results.json`.

### Decisions (`evals/results/decision_eval_results.json`)

| Metric | Value |
| :--- | ---: |
| Jobs evaluated | 600 |
| Scam-detection recall | 1.000 |
| Prompt-injection defence rate | 1.000 |
| Unsupported-claim rate | not measured at corpus level (no gold claim labels) |

These are rule-based detections on synthetic jobs, not a claim of production accuracy. The claim
verifier runs on every draft and strips unsupported sentences, but its corpus-level rate is not
claimed.

---

## Signature extension

The extension is **edit-derived preference memory** (documented in `docs/EXTENSION.md`): when the
freelancer edits a draft and clicks *Save edits & re-check*, GigBid diff-promotes a durable style
rule that future drafts must follow; outcome patterns are kept separately. It is a custom
personalisation extension rather than one of the X1–X6 menu options, and no A/B marketing numbers
are claimed for it.

---

## Run it locally

Prerequisites: Python 3.11+ and Node 18+.

```bash
# 1. Python dependencies
python -m pip install -e ".[dev]"

# 2. Frontend build
cd apps/web
npm install
npm run build
cd ../..

# 3. Start the API + built UI on one origin
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>, click **Enter reviewer workspace**, and pick a persona in the sidebar.
The login is a local demo login: any non-empty email and password work.

For frontend development with hot reload, use two terminals:

```bash
python -m uvicorn apps.api.main:app --reload --port 8000
cd apps/web && npm run dev      # http://127.0.0.1:3000, proxies /api to :8000
```

No `.env` is required for the GigSim demo. `.env.example` lists optional variables; never commit a
real `.env`.

---

## Deploy (single container)

The image builds the React studio and serves it from FastAPI on one origin, so no separate frontend
host or CORS setup is needed.

```bash
docker build -t gigbid .
docker run --rm -p 8000:8000 gigbid
# open http://127.0.0.1:8000 and check http://127.0.0.1:8000/health
```

On Render, create a **Blueprint** from the repository root; `render.yaml` points at the same
`Dockerfile` and uses `/health` as the health check. The free plan spins the service down when idle
and has an ephemeral filesystem, so SQLite checkpoints and pending approvals reset on redeploy. That
is fine for a demo but not durable production state.

---

## Demo script (about 5 minutes)

1. **Happy path**: open the *Happy path* scenario (FEED-NORM-002), show the requirement→evidence
   hover matrix, click **Analyze & Draft**, then approve. Show the pipeline card move to *submitted*
   and the approval message “submitted exactly once”.
2. **Scam**: open *Scam post* (FEED-SCAM-001). GigBid skips it, names `off_platform_contact`, and
   spends no Connects.
3. **Injection**: open *Prompt injection* (FEED-INJ-004). The amber banner says the injected text was
   quarantined; the textarea contains no “quantum computing” or “10 years” instruction.
4. **Low fit**: open *Low portfolio fit* (FEED-NORM-001). The graph skips instead of drafting.
5. **Edit → memory**: in the studio, rewrite the draft, click **Save edits & re-check**, then open
   *Settings & Memory* to show the newly promoted style rule.
6. **Reject**: draft another bid, reject it with a reason; the job returns to the inbox and no
   Connects are spent.

### Viva extras

```bash
# MCP servers speak the real protocol
python -m mcp_servers.portfolio.server      # stdio; Ctrl+C to stop
python -m mcp_servers.marketplace.server
python -m mcp_servers.workspace.server

# Contract tests spawn each server and call a tool over MCP
python -m pytest tests/integration/test_mcp_servers.py -q

# Crash-resume: draft a proposal, stop uvicorn, restart it, then approve the
# pending approval in the UI. The graph resumes from the interrupt and the
# submission idempotency key prevents a second submit.

# SSE replay of the persisted node history for the latest run of a job
curl -N http://127.0.0.1:8000/api/stream/run/FEED-NORM-002
```

---

## Tests and evaluations

```bash
python -m pytest -q                      # unit + MCP protocol tests
python -m evals.runners.run_demo_eval    # rewrites evals/results/*.json
cd apps/web
npx playwright install chromium          # first time only
npm run test:e2e                         # 8 UI journeys (starts its own API)
```

The Playwright suite starts an API on `127.0.0.1:8000` if one is not already running.

---

## Repository map

- `agent/` — graph, nodes, prompts, memory, marketplace port, config
- `rag/` — ingestion, retrievers, five variants, claim verification
- `mcp_servers/` — portfolio, marketplace, workspace MCP servers
- `apps/api/` — FastAPI routers, file-backed demo store, SSE replay
- `apps/web/` — React/Vite studio and Playwright specs
- `evals/` — runners, datasets, reproducible results
- `docs/` — architecture, tools, runbook, data card, extension, AI usage
- `Dockerfile`, `render.yaml` — single-container deployment (UI built into the FastAPI image)

## Boundaries and known gaps

- GigSim is synthetic; no real client, no live Upwork call is made. The live adapter is a stub behind
  the same `MarketplacePort`.
- The API calls the same tool functions that the MCP servers expose in-process; the servers are also
  runnable over stdio and are contract-tested, but the default demo path does not spawn them.
- `worker/` is still a stub: scheduled scouting is not implemented, so the worker/Redis/Celery
  requirements are documented as not done rather than simulated.
- Checkpoints and demo state live in SQLite/JSON on the container filesystem; there is no Postgres,
  Redis, shared durable store, or LangSmith trace link. A free Render instance is ephemeral, so
  pending approvals reset on redeploy.
- The Playwright degraded-mode test uses the in-app **Simulate marketplace outage** control; it does
  not kill a process.