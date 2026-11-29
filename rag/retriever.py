import os
import yaml
from typing import List, Dict, Any
from rag.variants import v0_naive, v1_decomposition, v2_hybrid, v3_rerank, v8_agentic

VARIANTS = {
    "v0_naive": v0_naive.retrieve,
    "v1_decomposition": v1_decomposition.retrieve,
    "v2_hybrid": v2_hybrid.retrieve,
    "v3_rerank": v3_rerank.retrieve,
    "v8_agentic": v8_agentic.retrieve
}

def get_retriever():
    """Returns the retriever function specified in agent/config.yaml."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_file = os.path.join(base_dir, "agent", "config.yaml")
    variant_name = "v2_hybrid"
    if os.path.exists(config_file):
        with open(config_file, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
            variant_name = cfg.get("rag_variant", "v2_hybrid")
    return VARIANTS.get(variant_name, v2_hybrid.retrieve)

def retrieve_evidence(query: str, corpus: List[Dict[str, Any]], k: int = 5) -> List[Dict[str, Any]]:
    fn = get_retriever()
    return fn(query, corpus, k=k)
