"""Gupshup Service - WhatsApp message sending via Gupshup API.

Handles outbound WhatsApp messages through Gupshup's messaging API.
"""

import httpx
from typing import Optional

from shared_layer.logging import StructuredLogger, log_operation
from shared_layer.exceptions import OmInsightsException

logger = StructuredLogger.get_logger()

GUPSHUP_API_URL = "https://api.gupshup.io/wa/api/v1/msg"


class GupshupServiceError(OmInsightsException):
    """Exception for Gupshup service errors."""
    pass


class GupshupService:
    """Service for sending WhatsApp messages via Gupshup."""

    def __init__(self, api_key: str, app_name: str, source_number: Optional[str] = None):
        """
        Initialize Gupshup service.
        
        Args:
            api_key: Gupshup API key
            app_name: Gupshup app name
            source_number: Default source number (business WhatsApp)
        """
        self.api_key = api_key
        self.app_name = app_name
        self.source_number = source_number

    @log_operation(component="GupshupService")
    async def send_message(
        self,
        to: str,
        message: str,
        from_number: Optional[str] = None
    ) -> dict:
        """
        Send a text message via WhatsApp.
        
        Args:
            to: Recipient phone number (customer)
            message: Message text to send
            from_number: Source phone number (business), uses default if not provided
            
        Returns:
            Dict with status and message_id
        """
        source = from_number or self.source_number
        if not source:
            raise GupshupServiceError(
                message="Source number must be provided",
                component="GupshupService",
                stage="validation"
            )

        # Normalize phone numbers
        to_normalized = to.lstrip("+")
        source_normalized = source.lstrip("+")

        headers = {
            "apikey": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded"
        }

        payload = {
            "channel": "whatsapp",
            "source": source_normalized,
            "destination": to_normalized,
            "message": message,
            "src.name": self.app_name
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    GUPSHUP_API_URL,
                    headers=headers,
                    data=payload
                )
                
                result = response.json()
                
                if response.status_code == 200 and result.get("status") == "submitted":
                    logger.info(
                        "Message sent successfully",
                        component="GupshupService",
                        operation="send_message",
                        destination=to_normalized[:4] + "****",
                        message_id=result.get("messageId")
                    )
                    return {
                        "status": "sent",
                        "message_id": result.get("messageId")
                    }
                else:
                    logger.error(
                        "Failed to send message",
                        component="GupshupService",
                        operation="send_message",
                        status_code=response.status_code,
                        response=result
                    )
                    return {
                        "status": "failed",
                        "error": result.get("message", "Unknown error")
                    }

        except httpx.TimeoutException as e:
            logger.error(
                "Gupshup API timeout",
                component="GupshupService",
                operation="send_message",
                exc_info=e
            )
            return {"status": "failed", "error": "timeout"}
        except Exception as e:
            logger.error(
                f"Gupshup API error: {e}",
                component="GupshupService",
                operation="send_message",
                error_type=type(e).__name__,
                exc_info=e
            )
            return {"status": "failed", "error": str(e)}

    async def send_template_message(
        self,
        to: str,
        template_id: str,
        params: list,
        from_number: Optional[str] = None
    ) -> dict:
        """
        Send a template message (for business-initiated conversations).
        
        Args:
            to: Recipient phone number
            template_id: Gupshup template ID
            params: Template parameters
            from_number: Source phone number
            
        Returns:
            Dict with status and message_id
        """
        # Template messages have different payload structure
        # Implementation for future use
        logger.info(
            "Template message requested",
            component="GupshupService",
            operation="send_template_message",
            template_id=template_id
        )
        raise NotImplementedError("Template messages not yet implemented")
