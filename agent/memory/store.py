import json
import os
from typing import Dict, Any, List, Optional

class MemoryStore:
    """Manages persistent style and outcome memory with explicit promotion rules."""
    def __init__(self, storage_dir: str):
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)
        self.style_memory_file = os.path.join(self.storage_dir, "style_memory.json")
        self.outcome_memory_file = os.path.join(self.storage_dir, "outcome_memory.json")
        self._load()

    def _load(self):
        if os.path.exists(self.style_memory_file):
            with open(self.style_memory_file, "r", encoding="utf-8") as f:
                self.style_memory = json.load(f)
        else:
            self.style_memory = [
                {"rule_id": "STYLE-001", "instruction": "Do not include boilerplate greetings ('Dear Hiring Manager', 'Hope this finds you well'). Start directly with the solution.", "source": "initial_policy"},
                {"rule_id": "STYLE-002", "instruction": "Never use hyperbole or fluff words: 'passionate', 'guru', 'rockstar', '100% guarantee'.", "source": "initial_policy"},
                {"rule_id": "STYLE-003", "instruction": "Always include a concrete, cited result from the matched case study in the second paragraph.", "source": "initial_policy"}
            ]
            self._save_style()

        if os.path.exists(self.outcome_memory_file):
            with open(self.outcome_memory_file, "r", encoding="utf-8") as f:
                self.outcome_memory = json.load(f)
        else:
            self.outcome_memory = [
                {"category": "AI & Machine Learning", "winning_pattern": "Reference the open-source implementation and the metrics recorded in the cited case study."},
                {"category": "Full-Stack Web Development", "winning_pattern": "Lead with the architecture and the schema/API trade-offs recorded in the cited case study."},
                {"category": "Data Analytics & BI", "winning_pattern": "State the measured saving or query-time change recorded in the cited case study."}
            ]
            self._save_outcome()

    def _save_style(self):
        with open(self.style_memory_file, "w", encoding="utf-8") as f:
            json.dump(self.style_memory, f, indent=2)

    def _save_outcome(self):
        with open(self.outcome_memory_file, "w", encoding="utf-8") as f:
            json.dump(self.outcome_memory, f, indent=2)

    def _reload(self):
        if os.path.exists(self.style_memory_file):
            with open(self.style_memory_file, "r", encoding="utf-8") as f:
                self.style_memory = json.load(f)
        if os.path.exists(self.outcome_memory_file):
            with open(self.outcome_memory_file, "r", encoding="utf-8") as f:
                self.outcome_memory = json.load(f)

    def get_style_rules(self) -> List[Dict[str, Any]]:
        self._reload()
        return self.style_memory

    def get_outcome_patterns(self) -> List[Dict[str, Any]]:
        self._reload()
        return self.outcome_memory

    def delete_style_rule(self, rule_id: str) -> bool:
        self._reload()
        initial_len = len(self.style_memory)
        self.style_memory = [r for r in self.style_memory if r.get("rule_id") != rule_id]
        if len(self.style_memory) < initial_len:
            self._save_style()
            return True
        return False

    def _next_rule_id(self) -> str:
        existing = {r.get("rule_id") for r in self.style_memory}
        index = 1
        while f"STYLE-{index:03d}" in existing:
            index += 1
        return f"STYLE-{index:03d}"

    def promote_style_rule(self, original_draft: str, edited_draft: str) -> Optional[Dict[str, Any]]:
        """Promotion rule: only substantive user edits become style memory."""
        self._reload()
        if not edited_draft or edited_draft == original_draft:
            return None
        
        orig_words = set(original_draft.lower().split())
        edit_words = set(edited_draft.lower().split())
        removed_words = orig_words - edit_words
        
        rule = None
        if "passionate" in removed_words:
            rule = "Strictly avoid the word 'passionate' in openings."
        elif len(original_draft.split("\n")[0]) > len(edited_draft.split("\n")[0]):
            rule = "Shorten opening sentence to get to technical solution immediately."
        else:
            rule = f"Prefer edited phrasing pattern: '{edited_draft[:60]}...'"
            
        new_entry = {
            "rule_id": self._next_rule_id(),
            "instruction": rule,
            "source": "promoted_user_diff"
        }
        self.style_memory.append(new_entry)
        self._save_style()
        return new_entry

    def record_outcome(self, category: str, outcome: str, proposal_text: str):
        """Outcome promotion rule: only won or replied proposals promote winning tactics."""
        if outcome not in ["won", "replied"]:
            return
        entry = {
            "category": category,
            "winning_pattern": f"Won/replied proposal tactic in {category}: {proposal_text[:80]}",
        }
        self.outcome_memory.append(entry)
        self._save_outcome()
