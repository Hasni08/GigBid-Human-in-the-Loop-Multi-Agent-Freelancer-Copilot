from typing import List, Dict, Any
from rag.variants.v0_naive import retrieve as dense_retrieve

def decompose_requirements(query: str) -> List[str]:
    """Splits job requirements into individual queries."""
    lines = query.replace("Deliverables:", "\n").replace("Skills:", "\n").split("\n")
    reqs = [line.strip() for line in lines if len(line.strip()) > 10]
    return reqs if reqs else [query]

def retrieve(query: str, corpus: List[Dict[str, Any]], k: int = 5) -> List[Dict[str, Any]]:
    """V1 Requirement decomposition: retrieve per requirement, then union with deduplication."""
    sub_queries = decompose_requirements(query)
    seen_ids = set()
    combined = []
    
    for sq in sub_queries:
        res = dense_retrieve(sq, corpus, k=3)
        for item in res:
            e_id = item.get("evidence_id")
            if e_id not in seen_ids:
                seen_ids.add(e_id)
                combined.append(item)
                if len(combined) >= k:
                    break
        if len(combined) >= k:
            break
            
    return combined[:k]
