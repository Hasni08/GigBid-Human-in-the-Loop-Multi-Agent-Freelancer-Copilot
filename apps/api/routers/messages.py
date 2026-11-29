from fastapi import APIRouter
from typing import List, Dict, Any
import hashlib
from agent.marketplace_port import get_marketplace_adapter
from apps.api.schemas.models import MessageSendRequest

router = APIRouter(prefix="/messages", tags=["messages"])

CONVERSATIONS: List[Dict[str, Any]] = [
    {
        "conversation_id": "CONV-001",
        "client_name": "Marcus at FinTech Dynamics",
        "job_title": "Enterprise RAG Pipeline Integration",
        "unread": True,
        "history": [
            {"sender": "client", "text": "Hi Alex, we reviewed your proposal citing CS-AIML-01. Can you meet tomorrow to discuss the index latency?", "timestamp": "Today, 11:20 AM"}
        ],
        "draft_response": (
            "Hi Marcus, thank you for reaching out! Yes, I would be glad to walk through the benchmark results and latency profile. "
            "I have reserved tentative availability tomorrow at 10:00 AM EST or 2:30 PM EST. Please let me know which works best for your team."
        ),
        "suggested_slots": ["Tomorrow 10:00 AM EST", "Tomorrow 2:30 PM EST"],
        "intent": "interview_request",
        "awaiting_approval": True
    },
    {
        "conversation_id": "CONV-002",
        "client_name": "Elena at CloudScale Inc",
        "job_title": "Next.js 14 Multi-Tenant Dashboard",
        "unread": False,
        "history": [
            {"sender": "client", "text": "Can you bring your proposal bid down from $3,500 to $2,800?", "timestamp": "Yesterday"},
            {"sender": "freelancer", "text": "Thank you Elena. I can accommodate $2,800 if we scope phase 1 to core authentication and metrics dashboards, staging the secondary billing exports into phase 2.", "timestamp": "Yesterday"}
        ],
        "draft_response": None,
        "suggested_slots": [],
        "intent": "negotiation",
        "awaiting_approval": False
    }
]

@router.get("")
def list_conversations():
    return CONVERSATIONS

@router.post("/send")
def approve_and_send_message(req: MessageSendRequest):
    for c in CONVERSATIONS:
        if c["conversation_id"] == req.conversation_id:
            if req.action == "reject":
                c["draft_response"] = None
                c["awaiting_approval"] = False
                return {"status": "rejected_by_user", "conversation": c}
            key = hashlib.sha256(f"{req.conversation_id}:{req.message}".encode()).hexdigest()[:16]
            result = get_marketplace_adapter().send_message(req.conversation_id, req.message, key)
            c["history"].append({
                "sender": "freelancer",
                "text": req.message,
                "timestamp": "Just now"
            })
            c["draft_response"] = None
            c["awaiting_approval"] = False
            return {"status": "message_sent_to_marketplace", "marketplace": result, "conversation": c}
    return {"status": "error", "message": "Conversation not found"}
