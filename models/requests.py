"""Request/Response models for Channel Gateway.

Gupshup webhook payload models and internal message models.
"""

from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field


# ============================================================================
# Gupshup Webhook Models
# ============================================================================

class GupshupMessagePayload(BaseModel):
    """Inner payload containing the actual message content."""
    text: Optional[str] = None
    # Future: image, document, location, etc.


class GupshupPayload(BaseModel):
    """Gupshup webhook payload structure."""
    id: str = Field(..., description="Message ID from Gupshup")
    source: str = Field(..., description="Customer phone number (sender)")
    destination: str = Field(..., description="Business WhatsApp number")
    type: str = Field(..., description="Message type: text, image, etc.")
    payload: GupshupMessagePayload


class GupshupWebhook(BaseModel):
    """Complete Gupshup webhook request."""
    app: str = Field(..., description="Gupshup app name")
    timestamp: int = Field(..., description="Unix timestamp in milliseconds")
    version: int = Field(default=2, description="Webhook version")
    type: str = Field(..., description="Event type: message, message-event, etc.")
    payload: GupshupPayload

    class Config:
        json_schema_extra = {
            "example": {
                "app": "OmInsights",
                "timestamp": 1703750400000,
                "version": 2,
                "type": "message",
                "payload": {
                    "id": "ABGGFlA5FpafAgo6tHcNmNjXmuSf",
                    "source": "919876543210",
                    "destination": "919123456789",
                    "type": "text",
                    "payload": {
                        "text": "Do you have vegan options?"
                    }
                }
            }
        }


# ============================================================================
# Gupshup Status Webhook Models
# ============================================================================

class GupshupStatusPayload(BaseModel):
    """Status event payload from Gupshup."""
    id: str = Field(..., description="Message ID")
    destination: str = Field(..., description="Recipient phone number")
    type: str = Field(..., description="Status type: sent, delivered, read, failed")
    payload: Optional[dict] = None


class GupshupStatusWebhook(BaseModel):
    """Gupshup delivery status webhook."""
    app: str
    timestamp: int
    version: int = 2
    type: Literal["message-event"] = "message-event"
    payload: GupshupStatusPayload


# ============================================================================
# Internal Message Models
# ============================================================================

class NormalizedMessage(BaseModel):
    """Normalized message for internal processing."""
    message_id: str
    customer_phone: str
    business_phone: str
    business_id: str
    session_id: str
    message_type: str = "text"
    text: Optional[str] = None
    channel: str = "whatsapp"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Context Engine Request/Response
# ============================================================================

class ContextEngineRequest(BaseModel):
    """Request to Context Engine."""
    business_id: str
    session_id: str
    query: str
    channel: str = "whatsapp"
    customer_phone: Optional[str] = None


class ContextEngineResponse(BaseModel):
    """Response from Context Engine."""
    response: str
    session_id: str
    business_id: str
    tools_used: Optional[list] = None


# ============================================================================
# API Responses
# ============================================================================

class WebhookResponse(BaseModel):
    """Response to Gupshup webhook."""
    status: str = "ok"
    message_id: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    service: str = "channel-gateway"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
