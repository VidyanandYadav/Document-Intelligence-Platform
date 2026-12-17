"""
EKIS FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1.router import api_router

# --- App instance ---
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-powered platform for multi-document question answering, "
        "semantic search, and enterprise knowledge management."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# --- CORS ---
# Allow both Streamlit (8501) and React/Next.js (3000) frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:8501",   # Streamlit
        "http://localhost:3000",   # React / Next.js
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Mount all API routes ---
app.include_router(api_router)


# --- Lifecycle ---
@app.on_event("startup")
async def startup_event():
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"Debug mode: {settings.DEBUG}")
    print("API docs: http://localhost:8000/api/docs")


@app.on_event("shutdown")
async def shutdown_event():
    print("Shutting down EKIS...")


# --- System endpoints ---
@app.get("/health", tags=["System"])
async def health_check():
    """Basic health check used by Docker and monitoring."""
    from app.db.database import check_db_connection
    db_ok = check_db_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": "connected" if db_ok else "unreachable",
    }


@app.get("/", tags=["System"])
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "docs": "http://localhost:8000/api/docs",
    }
