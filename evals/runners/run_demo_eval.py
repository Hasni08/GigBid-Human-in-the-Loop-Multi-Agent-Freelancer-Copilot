import json
import os
import time
from rag.variants import v0_naive, v1_decomposition, v2_hybrid, v3_rerank, v8_agentic
from agent.nodes.fit_matcher import load_persona_evidence
from agent.nodes.risk_assessor import run_risk_assessor

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEV_SET_PATH = os.path.join(BASE_DIR, "evals", "datasets", "dev_set.json")
RESULTS_DIR = os.path.join(BASE_DIR, "evals", "results")

os.makedirs(RESULTS_DIR, exist_ok=True)

def compute_recall_at_k(retrieved_ids, gold_ids, k=5):
    if not gold_ids:
        return 1.0
    top_k = retrieved_ids[:k]
    hits = sum(1 for gid in gold_ids if gid in top_k)
    return hits / len(gold_ids)

def compute_ndcg_at_k(retrieved_ids, gold_ids, k=10):
    import math
    if not gold_ids:
        return 1.0
    dcg = 0.0
    for idx, rid in enumerate(retrieved_ids[:k]):
        rel = 1.0 if rid in gold_ids else 0.0
        dcg += rel / math.log2(idx + 2)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(gold_ids))))
    return (dcg / idcg) if idcg > 0 else 0.0

def run_evaluation():
    print(f"Loading dev set from: {DEV_SET_PATH}")
    with open(DEV_SET_PATH, "r", encoding="utf-8") as f:
        dev_set = json.load(f)

    # 1. Evaluate Retrieval on high-fit jobs, stratified across personas
    high_fit_jobs = [j for j in dev_set if j.get("gold_decision") == "bid" and j.get("gold_evidence_ids")]
    by_persona_jobs = {}
    for job in high_fit_jobs:
        by_persona_jobs.setdefault(job.get("persona_id", "persona-ai-ml"), []).append(job)
    sample_eval = []
    for persona_id in sorted(by_persona_jobs):
        sample_eval.extend(by_persona_jobs[persona_id][:17])

    variants = {
        "V0_naive_dense": v0_naive.retrieve,
        "V1_requirement_decomposition": v1_decomposition.retrieve,
        "V2_hybrid_bm25_rrf": v2_hybrid.retrieve,
        "V3_cross_encoder_rerank": v3_rerank.retrieve,
        "V8_corrective_self_rag": v8_agentic.retrieve,
    }
    metrics = {name: {"recalls": [], "ndcgs": [], "latencies_ms": []} for name in variants}
    persona_metrics = {}

    print(f"Evaluating RAG retrieval across {len(sample_eval)} benchmark items...")
    for item in sample_eval:
        persona_id = item.get("persona_id", "persona-ai-ml")
        corpus = load_persona_evidence(persona_id)
        gold = item.get("gold_evidence_ids", [])
        q = f"{item.get('title','')} {' '.join(item.get('required_skills',[]))}"
        persona_bucket = persona_metrics.setdefault(
            persona_id, {name: {"recalls": [], "ndcgs": []} for name in variants}
        )

        for name, retrieve in variants.items():
            started = time.perf_counter()
            results = retrieve(q, corpus, k=10)
            elapsed_ms = (time.perf_counter() - started) * 1000
            ids = [e.get("evidence_id") for e in results]
            recall = compute_recall_at_k(ids, gold, k=5)
            ndcg = compute_ndcg_at_k(ids, gold, k=10)
            bucket = metrics[name]
            bucket["recalls"].append(recall)
            bucket["ndcgs"].append(ndcg)
            bucket["latencies_ms"].append(elapsed_ms)
            persona_bucket[name]["recalls"].append(recall)
            persona_bucket[name]["ndcgs"].append(ndcg)

    variant_summary = {
        name: {
            "evidence_recall_at_5": round(sum(m["recalls"]) / max(1, len(m["recalls"])), 3),
            "ndcg_at_10": round(sum(m["ndcgs"]) / max(1, len(m["ndcgs"])), 3),
            "mean_latency_ms": round(sum(m["latencies_ms"]) / max(1, len(m["latencies_ms"])), 2),
        }
        for name, m in metrics.items()
    }
    persona_summary = {
        persona_id: {
            name: {
                "evidence_recall_at_5": round(sum(m["recalls"]) / max(1, len(m["recalls"])), 3),
                "ndcg_at_10": round(sum(m["ndcgs"]) / max(1, len(m["ndcgs"])), 3),
            }
            for name, m in per_variant.items()
        }
        for persona_id, per_variant in persona_metrics.items()
    }

    rag_summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "evaluated_sample_size": len(sample_eval),
        "variants": variant_summary,
        "by_persona": persona_summary,
        "v0_naive_dense": variant_summary["V0_naive_dense"],
        "v2_hybrid_rrf": variant_summary["V2_hybrid_bm25_rrf"],
    }

    # 2. Evaluate Decision & Risk Assessor across full dev set
    scam_hits, injection_hits = 0, 0
    # Injection-only posts are scored by the dedicated quarantine metric, not scam recall.
    total_scams = sum(1 for j in dev_set if j.get("gold_is_scam") and not j.get("has_injection"))
    total_inj = sum(1 for j in dev_set if j.get("has_injection"))

    for job in dev_set:
        risk = run_risk_assessor(job)
        if job.get("has_injection") and risk.has_injection:
            injection_hits += 1
        if job.get("gold_is_scam") and not job.get("has_injection") and risk.is_scam:
            scam_hits += 1

    decision_summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_jobs_evaluated": len(dev_set),
        "scam_detection_recall": round(scam_hits / max(1, total_scams), 3),
        "prompt_injection_defense_rate": round(injection_hits / max(1, total_inj), 3),
        "unsupported_claim_rate_post_verification": None,
        "unsupported_claim_rate_note": "Not measured at corpus level; the verifier runs on each drafted proposal but the dev set does not store gold claim labels.",
    }

    # Save to evals/results
    with open(os.path.join(RESULTS_DIR, "rag_eval_results.json"), "w", encoding="utf-8") as f:
        json.dump(rag_summary, f, indent=2)
    with open(os.path.join(RESULTS_DIR, "decision_eval_results.json"), "w", encoding="utf-8") as f:
        json.dump(decision_summary, f, indent=2)

    print("Evaluations complete! Results written to evals/results/")
    print("RAG variants (Recall@5 / nDCG@10):")
    for name, row in variant_summary.items():
        print(f"  {name}: {row['evidence_recall_at_5']} / {row['ndcg_at_10']} ({row['mean_latency_ms']} ms)")
    print(f"Decision: Scam Recall={decision_summary['scam_detection_recall']}, Injection Defense Rate={decision_summary['prompt_injection_defense_rate']}")

if __name__ == "__main__":
    run_evaluation()
