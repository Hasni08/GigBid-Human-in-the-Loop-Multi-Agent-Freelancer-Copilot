# GigBid Portfolio MCP Server

Read-only portfolio evidence for the GigBid demo, exposed over the Model Context Protocol (stdio).

## Install

From the repository root:

```bash
python -m pip install -e ".[dev]"
```

## Run

```bash
python -m mcp_servers.portfolio.server
```

The process speaks MCP on stdin/stdout. Register it in an MCP client (see `.mcp.json`):

```json
{
  "mcpServers": {
    "gigbid-portfolio": {
      "command": "python",
      "args": ["-m", "mcp_servers.portfolio.server"]
    }
  }
}
```

## Tools

| Tool | Inputs | Read-only |
| :--- | :--- | :--- |
| `list_skills` | `persona_id` | yes |
| `get_case_study` | `evidence_id` | yes |
| `search_evidence` | `requirement`, `k`, `persona_id` | yes |

All tools declare `readOnlyHint=True` and `openWorldHint=False`; there are no write tools in this
server.

## Test

```bash
python -m pytest tests/integration/test_mcp_servers.py -q
```

The test starts this server with the official MCP Python client, lists the tools, calls
`search_evidence`, and asserts every tool is read-only.

## Data

Case studies live under `data/personas/<persona>/case_studies/*.json` and are synthetic
(`"data_provenance": "synthetic_calibrated"`). The server never writes to them.