"""
EKIS FastAPI application entry point.

This file creates the FastAPI app instance, registers routers,
configures CORS, and defines startup/shutdown lifecycle events.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.core.config import settings

# --- App instance ---
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-powered platform for multi-document question answering, "
        "semantic search, and enterprise knowledge management."
    ),
    docs_url="/api/docs",        # Swagger UI
    redoc_url="/api/redoc",      # ReDoc UI
    openapi_url="/api/openapi.json",
)

# --- CORS ---
# Allow the Streamlit frontend to call the API.
# In production, replace ["*"] origins with your exact domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Lifecycle events ---
@app.on_event("startup")
async def startup_event():
    """Runs once when the server starts."""
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"Debug mode: {settings.DEBUG}")
    print("API docs available at http://localhost:8000/api/docs")


@app.on_event("shutdown")
async def shutdown_event():
    """Runs once when the server shuts down."""
    print("Shutting down EKIS...")


# --- Health check ---
@app.get("/health", tags=["System"])
async def health_check():
    """
    Returns the application status and version.
    Used by Docker health checks and monitoring tools.
    """
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


# --- Root ---
@app.get("/", tags=["System"])
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "docs": "http://localhost:8000/api/docs",
    }
