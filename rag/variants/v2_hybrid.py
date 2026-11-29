import math
import re
from collections import Counter
from typing import List, Dict, Any

from rag.variants.v0_naive import retrieve as dense_retrieve

_TOKEN_RE = re.compile(r"[a-z0-9+#.]+")
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is",
    "it", "of", "on", "or", "our", "that", "the", "this", "to", "we", "with",
    "seeking", "expert", "senior", "professional", "system", "need", "need", "looking",
}


def tokenize(text: str) -> List[str]:
    return [t for t in _TOKEN_RE.findall((text or "").lower()) if t not in _STOPWORDS and len(t) > 1]


def _doc_text(item: Dict[str, Any]) -> str:
    title = item.get("title", "")
    skills = " ".join(item.get("skills", []))
    summary = item.get("summary", "")
    return f"{title} {title} {skills} {skills} {summary}"


def bm25_score(query_tokens: List[str], doc_tokens: List[str], avg_dl: float,
               idf: Dict[str, float], k1: float = 1.5, b: float = 0.75) -> float:
    score = 0.0
    doc_len = len(doc_tokens)
    counts = Counter(doc_tokens)
    for token in query_tokens:
        tf = counts.get(token, 0)
        if tf > 0:
            numerator = tf * (k1 + 1)
            denominator = tf + k1 * (1 - b + b * (doc_len / max(1.0, avg_dl)))
            score += idf.get(token, 0.0) * (numerator / denominator)
    return score


def retrieve(query: str, corpus: List[Dict[str, Any]], k: int = 5, rrf_k: int = 60) -> List[Dict[str, Any]]:
    """V2 Hybrid BM25 plus dense with Reciprocal Rank Fusion (RRF)."""
    dense_results = dense_retrieve(query, corpus, k=len(corpus))
    dense_rank = {item.get("evidence_id"): rank for rank, item in enumerate(dense_results, 1)}

    q_tokens = tokenize(query)
    doc_tokens = {item.get("evidence_id"): tokenize(_doc_text(item)) for item in corpus}
    avg_dl = sum(len(tokens) for tokens in doc_tokens.values()) / max(1, len(corpus))

    df: Dict[str, int] = {}
    for tokens in doc_tokens.values():
        for token in set(tokens):
            df[token] = df.get(token, 0) + 1
    n_docs = max(1, len(corpus))
    idf = {token: math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0) for token, freq in df.items()}

    bm25_scored = []
    for item in corpus:
        e_id = item.get("evidence_id")
        score = bm25_score(q_tokens, doc_tokens.get(e_id, []), avg_dl, idf)
        bm25_scored.append((score, item))
    bm25_scored.sort(key=lambda pair: pair[0], reverse=True)
    bm25_rank = {item.get("evidence_id"): rank for rank, (_, item) in enumerate(bm25_scored, 1)}

    rrf_scores = {}
    for item in corpus:
        e_id = item.get("evidence_id")
        r_dense = dense_rank.get(e_id, 999)
        r_bm25 = bm25_rank.get(e_id, 999)
        rrf_scores[e_id] = ((1.0 / (rrf_k + r_dense)) + (1.0 / (rrf_k + r_bm25)), item)

    ranked = sorted(rrf_scores.values(), key=lambda pair: pair[0], reverse=True)
    return [item for _, item in ranked[:k]]
