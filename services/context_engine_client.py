"""Context Engine Client - HTTP client for Context Engine service.

Handles communication with the Context Engine for query processing.
"""

import httpx
from typing import Optional

from shared_layer.logging import StructuredLogger, log_operation
from shared_layer.exceptions import OmInsightsException
from models.requests import ContextEngineRequest, ContextEngineResponse

logger = StructuredLogger.get_logger()


class ContextEngineClientError(OmInsightsException):
    """Exception for Context Engine client errors."""
    pass


class ContextEngineClient:
    """HTTP client for Context Engine service."""

    def __init__(self, base_url: str, timeout: float = 30.0):
        """
        Initialize Context Engine client.
        
        Args:
            base_url: Context Engine base URL (e.g., http://localhost:8000)
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @log_operation(component="ContextEngineClient")
    async def process_query(
        self,
        business_id: str,
        session_id: str,
        query: str,
        channel: str = "whatsapp",
        customer_phone: Optional[str] = None
    ) -> Optional[ContextEngineResponse]:
        """
        Send query to Context Engine for processing.
        
        Args:
            business_id: Business identifier
            session_id: Session identifier (customer_phone + business_id)
            query: Customer's message/query
            channel: Message channel (whatsapp, web, etc.)
            customer_phone: Customer's phone number
            
        Returns:
            ContextEngineResponse or None if failed
        """
        request = ContextEngineRequest(
            business_id=business_id,
            session_id=session_id,
            query=query,
            channel=channel,
            customer_phone=customer_phone
        )

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/v1/context-engine",
                    json=request.model_dump()
                )
                
                if response.status_code == 200:
                    data = response.json()
                    logger.info(
                        "Context Engine response received",
                        component="ContextEngineClient",
                        operation="process_query",
                        business_id=business_id,
                        session_id=session_id
                    )
                    return ContextEngineResponse(
                        response=data.get("response", ""),
                        session_id=session_id,
                        business_id=business_id,
                        tools_used=data.get("tools_used")
                    )
                else:
                    logger.error(
                        "Context Engine error response",
                        component="ContextEngineClient",
                        operation="process_query",
                        status_code=response.status_code,
                        business_id=business_id
                    )
                    return None

        except httpx.TimeoutException as e:
            logger.error(
                "Context Engine timeout",
                component="ContextEngineClient",
                operation="process_query",
                business_id=business_id,
                timeout=self.timeout,
                exc_info=e
            )
            return None
        except httpx.ConnectError as e:
            logger.error(
                "Context Engine connection failed",
                component="ContextEngineClient",
                operation="process_query",
                business_id=business_id,
                base_url=self.base_url,
                exc_info=e
            )
            return None
        except Exception as e:
            logger.error(
                f"Context Engine client error: {e}",
                component="ContextEngineClient",
                operation="process_query",
                business_id=business_id,
                error_type=type(e).__name__,
                exc_info=e
            )
            return None

    async def health_check(self) -> bool:
        """Check if Context Engine is healthy."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/health")
                return response.status_code == 200
        except Exception:
            return False
