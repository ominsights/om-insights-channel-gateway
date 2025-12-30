"""Channel Gateway API Routes.

Webhook endpoints for WhatsApp message processing via Gupshup.
"""

from fastapi import APIRouter, Depends, Request

from shared_layer.logging import StructuredLogger
from shared_layer.exceptions import api_handler
from models.requests import (
    GupshupWebhook,
    WebhookResponse,
    HealthResponse
)
from api.dependencies import get_webhook_service

logger = StructuredLogger.get_logger()

router = APIRouter(prefix="/v1", tags=["WhatsApp"])


@router.post(
    "/whatsapp/webhook",
    response_model=WebhookResponse,
    summary="Receive Gupshup WhatsApp webhook",
    description="Endpoint for Gupshup to send incoming WhatsApp messages"
)
@api_handler()
async def whatsapp_webhook(
    webhook: GupshupWebhook,
    webhook_service=Depends(get_webhook_service)
):
    """
    Process incoming WhatsApp message from Gupshup.
    
    Flow:
    1. Parse webhook payload
    2. Lookup business by destination phone
    3. Call Context Engine for response
    4. Send response back via Gupshup
    """
    result = await webhook_service.process_webhook(webhook)
    return result


@router.post(
    "/whatsapp/status",
    response_model=WebhookResponse,
    summary="Receive delivery status webhook",
    description="Endpoint for Gupshup delivery status callbacks"
)
@api_handler()
async def whatsapp_status(
    request: Request,
    webhook_service=Depends(get_webhook_service)
):
    """Process delivery status webhook from Gupshup."""
    payload = await request.json()
    result = await webhook_service.process_status_webhook(payload)
    return result


# Health check on main router
health_router = APIRouter(tags=["Health"])


@health_router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check"
)
async def health_check():
    """Service health check endpoint."""
    return HealthResponse()


@health_router.get(
    "/version",
    summary="Version info"
)
async def version():
    """Return service version."""
    return {"service": "channel-gateway", "version": "0.1.0"}
