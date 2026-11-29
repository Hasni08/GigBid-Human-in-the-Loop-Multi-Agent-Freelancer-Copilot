# Implementation Checklist

Status of the offline GigSim demo as of 2026-11-28. `[x]` = implemented and exercised locally.

- [x] Marketplace port with a GigSim adapter (`agent/marketplace_port.py`)
- [x] Portfolio MCP server over real MCP stdio, read-only annotations (`mcp_servers/portfolio`)
- [x] Marketplace MCP read/write tools with idempotency, dry run and annotations
- [x] Workspace MCP tools (calendar/email local mocks)
- [x] Synthetic personas: 60 case studies, 15 repos, 450 past proposals, 45 reviews
- [x] V0 dense baseline plus V1/V2/V3/V8 variants; V2 shipped
- [x] Claim splitting and evidence verification before the critic
- [x] Bid graph with parallel analyst / risk / fit fan-out
- [x] Deterministic conversation workflow with human-approved sends
- [x] Bounded critic loop (max 2) and compliance guard
- [x] LangGraph interrupts for submit and message send; Connects cost preview
- [x] SQLite checkpointing; crash-resume verified and exactly-once submission
- [x] UI screens: inbox, job detail, proposal studio, pipeline, messages, runs, analytics, settings
- [x] Unit hand-off tests, MCP protocol contract tests, 8 Playwright journeys
- [x] Reproducible results in `evals/results/` and honest docs
- [ ] **Worker/Redis scheduling** — `worker/` is still a stub
- [ ] **Live Upwork adapter** — stub behind `MarketplacePort`; no OAuth or live calls
- [ ] **Tracing stack** — no LangSmith/Langfuse trace ids; local run traces only
- [ ] **Hosted deployment / demo video / public MCP package** — not produced
- [ ] **Controlled tool-granularity experiment and proposal A/B test** — not run; no invented results
- [x] **R&D report DOCX** — `docs/GigBid_RD_Report.docx`, 9 pages, claims traced to `evals/results/`
- [ ] **PDF export** — convert the DOCX if the submission requires PDF