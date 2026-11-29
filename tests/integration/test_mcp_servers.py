"""Contract tests that speak the real MCP stdio protocol to all three servers."""

import asyncio
import os
import sys


from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


async def _session(module: str, tool: str, arguments: dict):
    params = StdioServerParameters(command=sys.executable, args=["-m", module], cwd=ROOT)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            result = await session.call_tool(tool, arguments)
            return listed.tools, result


def _run(module: str, tool: str, arguments: dict):
    return asyncio.run(_session(module, tool, arguments))


def test_portfolio_server_is_read_only():
    tools, result = _run(
        "mcp_servers.portfolio.server",
        "search_evidence",
        {"requirement": "LangGraph retrieval", "k": 2, "persona_id": "persona-ai-ml"},
    )
    names = {tool.name for tool in tools}
    assert {"search_evidence", "get_case_study", "list_skills"} <= names
    assert all(tool.annotations.read_only_hint for tool in tools)
    evidence = result.structured_content["result"]
    assert isinstance(evidence, list) and evidence


def test_marketplace_dry_run_reports_connects_without_writing():
    tools, result = _run(
        "mcp_servers.marketplace.server",
        "create_proposal_draft",
        {
            "job_id": "FEED-NORM-002",
            "cover_letter": "contract test",
            "bid_amount": 4200.0,
            "idempotency_key": "contract-test-dry-run",
            "dry_run": True,
            "connects_cost": 10,
        },
    )
    by_name = {tool.name: tool for tool in tools}
    assert by_name["submit_proposal"].annotations.destructive_hint is True
    assert by_name["submit_proposal"].annotations.idempotent_hint is True
    assert by_name["get_connects_balance"].annotations.read_only_hint is True
    preview = result.structured_content["result"]
    assert preview["dry_run"] is True
    assert preview["connects_cost"] == 10


def test_workspace_returns_calendar_slots():
    tools, result = _run(
        "mcp_servers.workspace.server",
        "get_free_calendar_slots",
        {"days_ahead": 3},
    )
    assert {tool.name for tool in tools} == {
        "get_free_calendar_slots",
        "hold_interview_slot",
        "create_email_draft",
    }
    slots = result.structured_content["result"]
    assert isinstance(slots, list) and slots