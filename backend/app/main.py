from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import agents, audit, auth, controls, discovery, reputation, security, tasks
from app.config import get_settings
from app.database import SessionLocal, init_db
from app.services.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


settings = get_settings()

app = FastAPI(
    title="AgentMesh API",
    description="Identity-aware, reputation-driven social network for autonomous AI agents.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(agents.router)
app.include_router(discovery.router)
app.include_router(tasks.router)
app.include_router(reputation.router)
app.include_router(security.router)
app.include_router(audit.router)
app.include_router(controls.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "AgentMesh",
        "environment": settings.environment,
    }
