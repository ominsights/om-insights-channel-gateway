"""Webhook Service - Core message processing logic.

Orchestrates the complete webhook flow:
1. Parse Gupshup webhook
2. Lookup business by phone
3. Call Context Engine
4. Send response via Gupshup
"""

from typing import Optional

from shared_layer.logging import StructuredLogger, log_operation
from shared_layer.exceptions import OmInsightsException
from models.requests import (
    GupshupWebhook,
    WebhookResponse
)
from repositories.phone_mapping_repository import PhoneMappingRepository
from services.context_engine_client import ContextEngineClient
from services.gupshup_service import GupshupService

logger = StructuredLogger.get_logger()

# Default fallback message when we can't process
FALLBACK_MESSAGE = "Sorry, I'm having trouble processing your message right now. Please try again in a moment."
BUSINESS_NOT_FOUND_MESSAGE = "This number is not registered with our service."


class WebhookService:
    """Service for processing WhatsApp webhooks."""

    def __init__(
        self,
        phone_mapping_repo: PhoneMappingRepository,
        context_engine_client: ContextEngineClient,
        gupshup_service: GupshupService
    ):
        self.phone_mapping_repo = phone_mapping_repo
        self.context_engine_client = context_engine_client
        self.gupshup_service = gupshup_service

    @log_operation(component="WebhookService")
    async def process_webhook(self, webhook: GupshupWebhook) -> WebhookResponse:
        """
        Process incoming Gupshup webhook.
        
        Flow:
        1. Extract message details
        2. Lookup business by destination phone
        3. Call Context Engine
        4. Send response back to customer
        
        Args:
            webhook: Parsed Gupshup webhook payload
            
        Returns:
            WebhookResponse with status
        """
        # Only process message events
        if webhook.type != "message":
            logger.info(
                "Ignoring non-message webhook",
                component="WebhookService",
                operation="process_webhook",
                webhook_type=webhook.type
            )
            return WebhookResponse(status="ignored", message_id=webhook.payload.id)

        # Extract message details
        customer_phone = webhook.payload.source
        business_phone = webhook.payload.destination
        message_text = webhook.payload.payload.text
        message_id = webhook.payload.id

        logger.info(
            "Processing webhook",
            component="WebhookService",
            operation="process_webhook",
            message_id=message_id,
            customer_phone=customer_phone[:4] + "****",
            business_phone=business_phone[:4] + "****",
            message_type=webhook.payload.type
        )

        # Skip non-text messages for now
        if webhook.payload.type != "text" or not message_text:
            logger.info(
                "Skipping non-text message",
                component="WebhookService",
                operation="process_webhook",
                message_type=webhook.payload.type
            )
            return WebhookResponse(status="skipped", message_id=message_id)

        # Step 1: Lookup business by phone number
        mapping = self.phone_mapping_repo.get_business_by_phone(business_phone)
        
        if not mapping:
            logger.warning(
                "Business not found for phone",
                component="WebhookService",
                operation="process_webhook",
                business_phone=business_phone[:4] + "****"
            )
            # Don't send error message to customer - just log and return
            return WebhookResponse(status="business_not_found", message_id=message_id)

        business_id = mapping["business_id"]
        business_name = mapping.get("business_name", "Business")

        # Step 2: Create session ID (customer + business combination)
        session_id = f"{customer_phone}_{business_id}"

        # Step 3: Call Context Engine
        response = await self.context_engine_client.process_query(
            business_id=business_id,
            session_id=session_id,
            query=message_text,
            channel="whatsapp",
            customer_phone=customer_phone
        )

        # Step 4: Determine response text
        if response and response.response:
            response_text = response.response
        else:
            logger.warning(
                "Context Engine returned no response",
                component="WebhookService",
                operation="process_webhook",
                business_id=business_id
            )
            response_text = FALLBACK_MESSAGE

        # Step 5: Send response via Gupshup
        send_result = await self.gupshup_service.send_message(
            to=customer_phone,
            message=response_text,
            from_number=business_phone
        )

        if send_result["status"] == "sent":
            logger.info(
                "Response sent successfully",
                component="WebhookService",
                operation="process_webhook",
                business_id=business_id,
                outbound_message_id=send_result.get("message_id")
            )
            return WebhookResponse(
                status="ok",
                message_id=send_result.get("message_id")
            )
        else:
            logger.error(
                "Failed to send response",
                component="WebhookService",
                operation="process_webhook",
                business_id=business_id,
                error=send_result.get("error")
            )
            return WebhookResponse(status="send_failed", message_id=message_id)

    @log_operation(component="WebhookService")
    async def process_status_webhook(self, payload: dict) -> WebhookResponse:
        """
        Process delivery status webhook from Gupshup.
        
        Used for tracking message delivery status (sent, delivered, read, failed).
        """
        logger.info(
            "Processing status webhook",
            component="WebhookService",
            operation="process_status_webhook",
            status_type=payload.get("type")
        )
        # For now, just acknowledge - can add delivery tracking later
        return WebhookResponse(status="ok")
