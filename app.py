"""Channel Gateway FastAPI Application.

WhatsApp message routing service for OmInsights platform.
Receives webhooks from Gupshup, routes to Context Engine, sends responses.
"""

import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared_layer.logging import StructuredLogger, LoggingMiddleware
from shared_layer.exceptions import register_exception_handlers
from api.routes import router, health_router

# Load environment variables
load_dotenv()

logger = StructuredLogger.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info(
        "Channel Gateway starting",
        component="app",
        operation="startup",
        context_engine_url=os.getenv("CONTEXT_ENGINE_URL", "http://localhost:8000")
    )
    yield
    logger.info("Channel Gateway shutting down", component="app", operation="shutdown")


# Create FastAPI app
app = FastAPI(
    title="OmInsights Channel Gateway",
    description="""
    WhatsApp message routing service for OmInsights platform.
    
    ## Features
    - Receives WhatsApp messages via Gupshup webhooks
    - Routes messages to Context Engine for AI processing
    - Sends responses back to customers via WhatsApp
    
    ## Endpoints
    - `POST /v1/whatsapp/webhook` - Receive incoming WhatsApp messages
    - `POST /v1/whatsapp/status` - Receive delivery status updates
    - `GET /health` - Health check
    """,
    version="0.1.0",
    lifespan=lifespan
)

# Register centralized exception handlers from shared_layer
debug_mode = os.getenv("ENVIRONMENT", "development") == "development"
register_exception_handlers(app, debug_mode=debug_mode)

# Add middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8002")),
        reload=True
    )
