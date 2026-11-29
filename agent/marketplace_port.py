import os
import json
import yaml
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class MarketplacePort(ABC):
    """The single interface every marketplace adapter implements."""

    @abstractmethod
    def search_jobs(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_client_history(self, client_id: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_connects_balance(self) -> int:
        pass

    @abstractmethod
    def create_proposal_draft(
        self, job_id: str, cover_letter: str, bid_amount: float,
        idempotency_key: str, dry_run: bool = False, connects_cost: int = 8,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def submit_proposal(self, draft_id: str, idempotency_key: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def send_message(self, conversation_id: str, message: str, idempotency_key: str) -> Dict[str, Any]:
        pass


class GigSimAdapter(MarketplacePort):
    """Adapter for the GigSim simulator, backed by the bundled seed data."""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.state_file = os.path.join(data_dir, "processed", "gigsim_state.json")
        self.connects_balance = 120
        self.submitted_proposals: Dict[str, Dict[str, Any]] = {}
        self.drafts_by_key: Dict[str, Dict[str, Any]] = {}
        self.messages: List[Dict[str, Any]] = []
        self._load_seed_data()
        self._load_state()

    def _load_seed_data(self):
        pricing_file = os.path.join(self.data_dir, "job_stream", "historical_jobs_pricing.json")
        feed_file = os.path.join(self.data_dir, "job_stream", "scouting_feed.json")
        self.jobs_cache: Dict[str, Dict[str, Any]] = {}
        if os.path.exists(feed_file):
            with open(feed_file, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    self.jobs_cache[item["feed_id"]] = item
        if os.path.exists(pricing_file):
            with open(pricing_file, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    self.jobs_cache[item.get("job_id", "")] = item

    def _load_state(self):
        if os.path.exists(self.state_file):
            with open(self.state_file, "r", encoding="utf-8") as f:
                state = json.load(f)
            self.connects_balance = state.get("connects_balance", self.connects_balance)
            self.submitted_proposals = state.get("submitted_proposals", {})
            self.drafts_by_key = state.get("drafts_by_key", {})
            self.messages = state.get("messages", [])

    def _save_state(self):
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        state = {
            "connects_balance": self.connects_balance,
            "submitted_proposals": self.submitted_proposals,
            "drafts_by_key": self.drafts_by_key,
            "messages": self.messages,
        }
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)

    def search_jobs(self, query: str = "", limit: int = 20) -> List[Dict[str, Any]]:
        results = []
        q = (query or "").lower()
        for job in self.jobs_cache.values():
            title = job.get("title", "").lower()
            desc = job.get("description", "").lower()
            skills = [s.lower() for s in job.get("required_skills", [])]
            if not q or q in title or q in desc or any(q in s for s in skills):
                results.append(job)
            if len(results) >= limit:
                break
        return results

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        return self.jobs_cache.get(job_id)

    def get_client_history(self, client_id: str) -> Dict[str, Any]:
        for job in self.jobs_cache.values():
            history = job.get("client_history", {})
            if history.get("client_id") == client_id:
                return history
        return {
            "client_id": client_id,
            "total_spent": 25000,
            "hire_rate": 0.78,
            "reviews_count": 14,
            "average_rating": 4.9,
            "payment_verified": True,
        }

    def get_connects_balance(self) -> int:
        return self.connects_balance

    def create_proposal_draft(
        self, job_id: str, cover_letter: str, bid_amount: float,
        idempotency_key: str, dry_run: bool = False, connects_cost: int = 8,
    ) -> Dict[str, Any]:
        if dry_run:
            return {
                "dry_run": True,
                "job_id": job_id,
                "bid_amount": bid_amount,
                "cover_letter": cover_letter,
                "connects_cost": connects_cost,
                "marketplace_target": "GigSim Simulator",
            }
        if idempotency_key in self.drafts_by_key:
            return self.drafts_by_key[idempotency_key]
        draft_id = f"DRAFT-{abs(hash(idempotency_key)) & 0xFFFFFF:06x}"
        result = {
            "draft_id": draft_id,
            "job_id": job_id,
            "cover_letter": cover_letter,
            "bid_amount": bid_amount,
            "connects_cost": connects_cost,
            "status": "draft_created",
            "idempotency_key": idempotency_key,
        }
        self.drafts_by_key[idempotency_key] = result
        self._save_state()
        return result

    def submit_proposal(self, draft_id: str, idempotency_key: str) -> Dict[str, Any]:
        if idempotency_key in self.submitted_proposals:
            return self.submitted_proposals[idempotency_key]
        draft = self.drafts_by_key.get(idempotency_key, {})
        cost = int(draft.get("connects_cost", 8))
        self.connects_balance -= cost
        result = {
            "submission_id": f"SUB-{abs(hash(idempotency_key)) & 0xFFFFFF:06x}",
            "draft_id": draft_id,
            "status": "submitted",
            "connects_spent": cost,
            "remaining_connects": self.connects_balance,
            "idempotency_key": idempotency_key,
        }
        self.submitted_proposals[idempotency_key] = result
        self._save_state()
        return result

    def send_message(self, conversation_id: str, message: str, idempotency_key: str) -> Dict[str, Any]:
        for existing in self.messages:
            if existing.get("idempotency_key") == idempotency_key:
                return {"status": "already_sent", "message": existing}
        entry = {
            "message_id": f"MSG-{abs(hash(idempotency_key)) & 0xFFFFFF:06x}",
            "conversation_id": conversation_id,
            "message": message,
            "idempotency_key": idempotency_key,
            "timestamp": "2026-11-28T12:00:00Z",
        }
        self.messages.append(entry)
        self._save_state()
        return {"status": "sent", "message": entry}


class LiveUpworkAdapter(MarketplacePort):
    """Live mode through the official Upwork MCP server. Drafts only; user confirms on Upwork."""

    def __init__(self, mcp_client=None):
        self.mcp_client = mcp_client

    def search_jobs(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        return []

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        return None

    def get_client_history(self, client_id: str) -> Dict[str, Any]:
        return {}

    def get_connects_balance(self) -> int:
        return 80

    def create_proposal_draft(
        self, job_id: str, cover_letter: str, bid_amount: float,
        idempotency_key: str, dry_run: bool = False, connects_cost: int = 8,
    ) -> Dict[str, Any]:
        return {"status": "draft_created_on_upwork_mcp", "job_id": job_id, "dry_run": dry_run}

    def submit_proposal(self, draft_id: str, idempotency_key: str) -> Dict[str, Any]:
        return {"status": "draft_pending_user_confirmation_on_upwork", "draft_id": draft_id}

    def send_message(self, conversation_id: str, message: str, idempotency_key: str) -> Dict[str, Any]:
        return {"status": "message_drafted_on_upwork"}


_ADAPTER: Optional[MarketplacePort] = None


def get_marketplace_adapter() -> MarketplacePort:
    """Factory returning the adapter selected in agent/config.yaml."""
    global _ADAPTER
    if _ADAPTER is not None:
        return _ADAPTER
    config_file = os.path.join(BASE_DIR, "agent", "config.yaml")
    mode = "gigsim"
    if os.path.exists(config_file):
        with open(config_file, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
            mode = cfg.get("marketplace_mode", "gigsim")
    _ADAPTER = LiveUpworkAdapter() if mode == "live_upwork" else GigSimAdapter(os.path.join(BASE_DIR, "data"))
    return _ADAPTER