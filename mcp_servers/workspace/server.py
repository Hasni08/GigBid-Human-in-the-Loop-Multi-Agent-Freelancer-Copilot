"""
Workspace MCP Server (Calendar & Email drafts).

Served over the Model Context Protocol (stdio). Slots and email drafts are
local demo data; nothing is sent to a real calendar or inbox.
"""

import hashlib
from typing import List, Dict, Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

server = MCPServer(
    "gigbid-workspace",
    instructions="Interview scheduling and email drafting for the GigBid demo workspace.",
)


@server.tool(
    name="get_free_calendar_slots",
    description="Returns available interview slots for the next few days.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def get_free_calendar_slots(days_ahead: int = 3) -> List[str]:
    """Returns available interview slots from the demo calendar."""
    return [
        "Tomorrow at 10:00 AM EST",
        "Tomorrow at 2:30 PM EST",
        "Thursday at 11:00 AM EST",
        "Friday at 3:00 PM EST",
    ]


@server.tool(
    name="hold_interview_slot",
    description="Places a tentative hold on the freelancer's calendar.",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False),
)
def hold_interview_slot(slot: str, client_name: str) -> Dict[str, Any]:
    """Places a tentative hold on the freelancer's calendar."""
    digest = hashlib.sha256(f"{slot}|{client_name}".encode("utf-8")).hexdigest()[:8]
    return {
        "status": "tentative_hold_created",
        "slot": slot,
        "client": client_name,
        "calendar_event_id": f"CAL-HOLD-{digest}",
    }


@server.tool(
    name="create_email_draft",
    description="Creates an unsent draft email in the demo mailbox.",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False),
)
def create_email_draft(recipient: str, subject: str, body: str) -> Dict[str, Any]:
    """Creates a draft email in the demo mailbox."""
    digest = hashlib.sha256(subject.encode("utf-8")).hexdigest()[:8]
    return {
        "status": "email_draft_created",
        "recipient": recipient,
        "subject": subject,
        "draft_id": f"GMAIL-DRAFT-{digest}",
    }


if __name__ == "__main__":
    server.run()