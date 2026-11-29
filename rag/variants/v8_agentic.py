from typing import List, Dict, Any
from rag.variants.v3_rerank import retrieve as rerank_retrieve

def grade_evidence(query: str, evidence: List[Dict[str, Any]], threshold: float = 2.0) -> bool:
    """Grades whether retrieved evidence has sufficient technical confidence."""
    if not evidence:
        return False
    q_words = set(query.lower().split())
    top_doc = f"{evidence[0].get('title','')} {evidence[0].get('summary','')}".lower()
    matches = sum(1 for w in q_words if w in top_doc and len(w) > 4)
    return matches >= threshold

def retrieve(query: str, corpus: List[Dict[str, Any]], k: int = 5) -> List[Dict[str, Any]]:
    """V8 Corrective / Self-RAG loop: grade evidence, rewrite query if weak, or refuse."""
    initial_results = rerank_retrieve(query, corpus, k=k)
    if grade_evidence(query, initial_results):
        return initial_results
        
    # Query expansion & retry
    expanded_query = query + " production system implementation engineering benchmark architecture"
    refined_results = rerank_retrieve(expanded_query, corpus, k=k)
    return refined_results if refined_results else initial_results
