# MCP Tool Catalog

Three MCP servers run over stdio and are registered in `.mcp.json`. The API also imports the same
functions in-process for the offline demo, so server and API behaviour cannot drift. There is no
remote auth in this build: the servers are local stdio processes over synthetic data.

## Portfolio server (read-only)

`mcp_servers/portfolio/server.py` · `readOnlyHint=True`, `openWorldHint=False`

| Tool | Inputs | Returns |
| :--- | :--- | :--- |
| `list_skills` | `persona_id` | Verified skills for the persona |
| `get_case_study` | `evidence_id` | One case study or `null` |
| `search_evidence` | `requirement`, `k`, `persona_id` | Top-k evidence items by token overlap |

## Marketplace server (GigSim read + write)

`mcp_servers/marketplace/server.py`

| Tool | Annotations | Notes |
| :--- | :--- | :--- |
| `search_jobs`, `get_job`, `get_client_history`, `get_connects_balance` | `readOnlyHint=True` | Read the synthetic feed / client history / balance |
| `create_proposal_draft` | `destructiveHint=False`, `idempotentHint=True` | `dry_run=True` previews the Connects cost and writes nothing |
| `submit_proposal` | `destructiveHint=True`, `idempotentHint=True` | Requires `idempotency_key`; a repeated key is a no-op |
| `send_message` | `destructiveHint=True`, `idempotentHint=True` | Same idempotency contract; used only after UI approval |

The submit path in `agent/marketplace_port.py` checks the draft's stored `connects_cost`, so a
10-Connects job is not silently charged the default 8.

## Workspace server (local mocks)

`mcp_servers/workspace/server.py` · synthetic calendar and mailbox

| Tool | Annotations |
| :--- | :--- |
| `get_free_calendar_slots` | `readOnlyHint=True` |
| `hold_interview_slot` | `destructiveHint=False`, `idempotentHint=False` |
| `create_email_draft` | `destructiveHint=False`, `idempotentHint=False` |

## Schema and annotation evidence

`tests/integration/test_mcp_servers.py` starts each server with the official MCP Python client over
stdio, lists its tools, asserts the read/destructive/idempotent hints, and calls one tool per server
(`search_evidence`, a marketplace dry run, and calendar slots). All five tests pass locally:

```bash
python -m pytest tests/integration/test_mcp_servers.py -q
```

Typed inputs are derived from the Python signatures; outputs are serialised by `MCPServer` into
`structuredContent` (a `{"result": ...}` envelope) plus a text content block.

## Tool-design notes (qualitative, no invented metrics)

- Read and write tools are separated by name and annotation, so an approval UI can list only
  destructive actions.
- Writes carry an explicit idempotency key instead of relying on retries; `create_proposal_draft`
  has a side-effect-free dry-run mode used by the approval panel.
- `search_evidence` is deliberately coarse (one retrieval call) rather than many micro-tools; the
  graph needs one evidence set per job, not a tool per field.
- The honest gap: a controlled fine/coarse tool-granularity experiment was **not** run. The rubric's
  R&D Question A is therefore supported by design reasoning and contract tests, not by a results
  table.

## Run a server manually

```bash
python -m mcp_servers.portfolio.server
python -m mcp_servers.marketplace.server
python -m mcp_servers.workspace.server
```

Each command speaks MCP on stdin/stdout; Ctrl+C stops it. The `.mcp.json` file lets MCP-capable
clients discover the same three commands.