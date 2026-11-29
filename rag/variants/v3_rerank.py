from typing import List, Dict, Any
from rag.variants.v2_hybrid import retrieve as hybrid_retrieve

def cross_encoder_scoring(query: str, doc_text: str) -> float:
    """Simulates cross-encoder exact token interaction score."""
    q_words = set(query.lower().split())
    doc_words = set(doc_text.lower().split())
    intersection = q_words.intersection(doc_words)
    # Give higher weight to rare tech terms (camelCase or hyphens)
    tech_boost = sum(1.5 for w in intersection if "-" in w or len(w) > 6)
    return len(intersection) + tech_boost

def retrieve(query: str, corpus: List[Dict[str, Any]], k: int = 5, candidate_k: int = 15) -> List[Dict[str, Any]]:
    """V3 Cross-encoder reranker over hybrid candidates."""
    candidates = hybrid_retrieve(query, corpus, k=candidate_k)
    scored = []
    for item in candidates:
        text = f"{item.get('title','')} {item.get('summary','')} {' '.join(item.get('skills',[]))}"
        score = cross_encoder_scoring(query, text)
        scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:k]]
