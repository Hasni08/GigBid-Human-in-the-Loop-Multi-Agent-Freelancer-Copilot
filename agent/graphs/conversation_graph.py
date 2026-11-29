from agent.state import ConversationGraphState
from agent.nodes.client_liaison import run_client_liaison

class ConversationGraphWorkflow:
    """Orchestrates incoming client messages, intent classification, and human approval for replies."""
    
    def process_message(self, conversation_id: str, client_id: str, message: str, persona_id: str) -> ConversationGraphState:
        res = run_client_liaison(message, client_id, persona_id)
        
        state: ConversationGraphState = {
            "conversation_id": conversation_id,
            "client_id": client_id,
            "job_id": "JOB-DISCUSS",
            "persona_id": persona_id,
            "messages": [{"sender": "client", "text": message}],
            "latest_client_message": message,
            "intent_classification": res["intent_classification"],
            "draft_response": res["draft_response"],
            "proposed_slots": res["proposed_slots"],
            "human_approved": False,
            "status": "awaiting_approval",
            "execution_traces": [
                {"node": "client_liaison", "intent": res["intent_classification"], "status": "drafted"}
            ]
        }
        return state

conversation_graph = ConversationGraphWorkflow()
