import hashlib
import math
from typing import List, Dict, Any

def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)

def pseudo_dense_embed(text: str, dim: int = 64) -> List[float]:
    """Generates deterministic dense representation from text tokens."""
    vec = [0.0] * dim
    words = text.lower().split()
    for i, w in enumerate(words):
        h = int(hashlib.md5(w.encode("utf-8")).hexdigest(), 16) % dim
        vec[h] += 1.0 / (1.0 + i * 0.05)
    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec

def retrieve(query: str, corpus: List[Dict[str, Any]], k: int = 5) -> List[Dict[str, Any]]:
    """V0 Naive Dense baseline: whole query embedded and ranked by cosine similarity."""
    q_vec = pseudo_dense_embed(query)
    scored = []
    for item in corpus:
        item_text = f"{item.get('title', '')} {item.get('summary', '')} {' '.join(item.get('skills', []))}"
        doc_vec = pseudo_dense_embed(item_text)
        sim = cosine_similarity(q_vec, doc_vec)
        scored.append((sim, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:k]]
