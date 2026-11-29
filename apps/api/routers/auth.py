from fastapi import APIRouter, HTTPException
from apps.api.schemas.models import UserProfile, LoginRequest

router = APIRouter(prefix="/auth", tags=["auth"])

PROFILES = {
    "persona-ai-ml": UserProfile(
        user_id="user-001", username="Dr. Alex Chen", persona_id="persona-ai-ml",
        connected_account="GigSim Simulator (Sandbox)", hourly_rate=85.0,
        weekly_connects_budget=60, autonomy_level="auto_skip_low_fit",
    ),
    "persona-fullstack": UserProfile(
        user_id="user-002", username="Elena Rostova", persona_id="persona-fullstack",
        connected_account="GigSim Simulator (Sandbox)", hourly_rate=75.0,
        weekly_connects_budget=50, autonomy_level="review_all",
    ),
    "persona-data-analyst": UserProfile(
        user_id="user-003", username="Sarah Jenkins", persona_id="persona-data-analyst",
        connected_account="GigSim Simulator (Sandbox)", hourly_rate=65.0,
        weekly_connects_budget=40, autonomy_level="review_all",
    ),
}

CURRENT_USER = PROFILES["persona-ai-ml"]


def _profile_for(persona_id: str) -> UserProfile:
    if "full" in persona_id:
        return PROFILES["persona-fullstack"]
    if "data" in persona_id:
        return PROFILES["persona-data-analyst"]
    return PROFILES["persona-ai-ml"]


@router.get("/me", response_model=UserProfile)
def get_current_user():
    return CURRENT_USER


@router.post("/login", response_model=UserProfile)
def login(req: LoginRequest):
    if not req.email.strip() or not req.password.strip():
        raise HTTPException(status_code=400, detail="Email and password are required")
    global CURRENT_USER
    CURRENT_USER = _profile_for(req.persona_id)
    return CURRENT_USER


@router.post("/persona/{persona_id}", response_model=UserProfile)
def switch_persona(persona_id: str):
    global CURRENT_USER
    CURRENT_USER = _profile_for(persona_id)
    return CURRENT_USER