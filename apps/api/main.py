import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from apps.api.routers import auth, jobs, proposals, approvals, messages, runs, analytics, settings, portfolio
from apps.api import streaming

app = FastAPI(
    title="GigBid API",
    version="1.0.0",
    description="Multi-Agent Freelancer Copilot Backend powered by LangGraph, MCP, and Advanced RAG."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all API routers
app.include_router(auth.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(proposals.router, prefix="/api")
app.include_router(approvals.router, prefix="/api")
app.include_router(messages.router, prefix="/api")
app.include_router(runs.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(settings.router, prefix="/api")
app.include_router(portfolio.router, prefix="/api")
app.include_router(streaming.router, prefix="/api")

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "gigbid-api",
        "marketplace_mode": "GigSim (Connected)",
        "version": "1.0.0"
    }

# Serve static frontend build if present
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB_DIST = os.path.join(BASE_DIR, "apps", "web", "dist")

if os.path.exists(WEB_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(WEB_DIST, "assets")), name="assets")
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Not found")
        file_path = os.path.join(WEB_DIST, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(WEB_DIST, "index.html"))
