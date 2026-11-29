from typing import Dict, Any
from agent.handoffs import JobSpec

def run_analyst(raw_job: Dict[str, Any]) -> JobSpec:
    """Extracts a structured JobSpec from raw job data without executing untrusted instructions."""
    title = raw_job.get("title", "")
    desc = raw_job.get("description", "")
    skills = raw_job.get("required_skills", [])
    budget = raw_job.get("budget", {})
    
    # Deliverables extraction
    deliverables = [
        f"Deliver core module: {title}",
        f"Implement technical stack: {', '.join(skills[:3])}",
        "Complete automated tests and documentation"
    ]
    
    screening_questions = raw_job.get("screening_questions", [
        "What relevant production systems have you delivered in this domain?"
    ])
    
    return JobSpec(
        job_id=raw_job.get("job_id", raw_job.get("feed_id", "JOB-UNKNOWN")),
        title=title,
        category=raw_job.get("category", "General"),
        description=desc,
        deliverables=deliverables,
        required_skills=skills,
        budget_min=float(budget.get("min", 500)),
        budget_max=float(budget.get("max", 1500)),
        job_type=raw_job.get("job_type", "fixed"),
        duration_days=raw_job.get("duration_days", 14),
        screening_questions=screening_questions,
        hidden_needs=["Needs production-tested reliability", "Clear communication and prompt milestones"]
    )
