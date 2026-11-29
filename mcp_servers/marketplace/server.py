"""
Marketplace MCP Server (GigSim, read + write).

Served over the Model Context Protocol (stdio). Every write tool carries an
idempotency key and the draft tool supports ``dry_run`` so the graph can
preview Connects spend without touching the marketplace.

Annotated with readOnlyHint, destructiveHint and idempotentHint.
"""

from typing import Dict, Any, List, Optional

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from agent.marketplace_port import get_marketplace_adapter

adapter = get_marketplace_adapter()

server = MCPServer(
    "gigbid-marketplace",
    instructions="GigSim marketplace facade. Reads are free; writes require an idempotency key.",
)


@server.tool(
    name="search_jobs",
    description="Search marketplace job postings.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def search_jobs(query: str = "", limit: int = 20) -> List[Dict[str, Any]]:
    """Search marketplace job postings."""
    return adapter.search_jobs(query, limit)


@server.tool(
    name="get_job",
    description="Retrieve full details of a specific job.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve full details of a specific job."""
    return adapter.get_job(job_id)


@server.tool(
    name="get_client_history",
    description="Retrieve client ratings and lifetime spend.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def get_client_history(client_id: str) -> Dict[str, Any]:
    """Retrieve client ratings and lifetime spend."""
    return adapter.get_client_history(client_id)


@server.tool(
    name="get_connects_balance",
    description="Retrieve current account Connects balance.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def get_connects_balance() -> int:
    """Retrieve current account Connects balance."""
    return adapter.get_connects_balance()


@server.tool(
    name="create_proposal_draft",
    description="Create a proposal draft, or preview Connects spend when dry_run=True.",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False),
)
def create_proposal_draft(
    job_id: str,
    cover_letter: str,
    bid_amount: float,
    idempotency_key: str,
    dry_run: bool = False,
    connects_cost: int = 8,
) -> Dict[str, Any]:
    """Creates a proposal draft. Dry run returns only the predicted cost."""
    return adapter.create_proposal_draft(
        job_id,
        cover_letter,
        bid_amount,
        idempotency_key,
        dry_run=dry_run,
        connects_cost=connects_cost,
    )


@server.tool(
    name="submit_proposal",
    description="Submit a proposal and spend Connects. Repeating the same idempotency key is a no-op.",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=True, openWorldHint=False),
)
def submit_proposal(draft_id: str, idempotency_key: str) -> Dict[str, Any]:
    """Submits a proposal and spends Connects."""
    return adapter.submit_proposal(draft_id, idempotency_key)


@server.tool(
    name="send_message",
    description="Send a message to the client. Repeating the same idempotency key is a no-op.",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=True, openWorldHint=False),
)
def send_message(conversation_id: str, message: str, idempotency_key: str) -> Dict[str, Any]:
    """Sends a message to the client."""
    return adapter.send_message(conversation_id, message, idempotency_key)


if __name__ == "__main__":
    server.run()