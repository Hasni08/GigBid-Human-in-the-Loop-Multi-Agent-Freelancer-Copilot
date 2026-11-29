# AI Assistant Transparency Log

**Policy**: AI-4016 R&D Assignment · **Maintained by**: student author

## 1. Tool used

- **Qoder (agentic coding assistant)** — used in this workspace to inspect the assignment, wire the
  LangGraph bid graph, implement MCP servers, fix UI flows, write tests, and rewrite documentation.
- No other hosted coding assistant is claimed here. All generated changes were reviewed and run
  locally (`pytest`, Playwright, evaluation runner, manual browser checks).

## 2. Scope

| Area | Files | What the assistant did |
| :--- | :--- | :--- |
| Graph | `agent/graphs/bid_graph.py`, `agent/state.py`, `agent/nodes/*` | Parallel fan-out, bounded critic, interrupt/approval, SQLite checkpoints |
| Tools | `mcp_servers/*/server.py` | Registered existing functions as real MCP stdio tools with annotations |
| RAG | `rag/variants/*`, `rag/verify.py`, `evals/runners/run_demo_eval.py` | Deterministic embeddings, BM25+RRF, variant evaluation |
| API | `apps/api/routers/*`, `apps/api/store.py`, `apps/api/streaming.py` | Persona ranking, approvals, analytics, SSE replay, file-backed state |
| UI | `apps/web/src/App.tsx`, `apps/web/tests/e2e/*` | Inbox, studio, pipeline, messages, runs, settings, Playwright journeys |
| Docs | `README.md`, `docs/*` | Replaced template marketing claims with measured/local-only statements |

## 3. Errors caught during the work

1. **MCP SDK rename**: `fastmcp.FastMCP` does not exist in MCP Python SDK 2.x. The assistant probed
   the installed package, switched to `mcp.server.mcpserver.MCPServer`, and verified each server with
   the official `ClientSession` over stdio (now `tests/integration/test_mcp_servers.py`).
2. **Non-deterministic evaluation**: Python's per-process hash randomisation changed pseudo-dense
   embeddings between runs. Replaced with an MD5-derived index so result files are reproducible.
3. **Injection misclassification**: early risk rules flagged injected posts as scams with a clean
   draft path. Added explicit injection signatures and made injection quarantine (score 0.35) rather
   than a scam skip, then asserted in Playwright that injected phrases never enter the textarea.
4. **Connects cost drift**: the adapter always spent 8 Connects. Threaded the job's `connects_cost`
   through the draft, dry-run preview and submit path.
5. **Template docs were fabricated**: the original README/EXTENSION/TOOLS/DATA_CARD claimed live URLs,
   LangSmith traces, 94.2% recall and Kaggle corpora that do not exist. They were rewritten from the
   actual result files and repository contents; no numbers were invented.

## 4. Policy notes

- No `.env` or credentials are committed; `.env.example` contains placeholders only.
- The provided `gigsim/` directory (if present) was not modified.
- Nothing is sent to a marketplace or client without human approval; the demo is synthetic.
- Evaluation numbers in `evals/results/` were produced by running the local runner, not copied from
  the template.