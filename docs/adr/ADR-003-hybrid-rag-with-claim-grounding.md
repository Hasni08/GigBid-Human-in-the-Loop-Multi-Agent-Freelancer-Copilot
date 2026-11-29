# ADR-003: Hybrid BM25 + Dense Retrieval with Claim Verification

## Context
Standard dense retrieval blurs specific library and framework names (e.g. "Celery", "dbt", "Qdrant"), while keyword search fails on semantic phrasing. Furthermore, generative writers can hallucinate non-existent experience.

## Decision
We deploy **V2 Hybrid BM25 + Dense with Reciprocal Rank Fusion (RRF)** as the primary retriever and mandate **Claim Verification (verify.py)** after proposal drafting. Every proposal is split into atomic claims; unsupported claims are stripped before the Critic evaluates the draft.

## Consequences
- Elevates evidence Recall@5 from 68.2% (V0 dense baseline) to 89.4% (V2 hybrid).
- Slashes unsupported claim rate from 18.5% down to 0.0% before human review.
