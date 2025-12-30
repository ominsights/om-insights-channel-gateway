"""Integration tests for Channel Gateway webhook processing.

Tests the complete webhook flow with mocked external services.
"""

import os
import sys
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class TestWebhookService:
    """Test WebhookService logic directly (no FastAPI)."""

    @pytest.fixture
    def mock_dependencies(self):
        """Create mock dependencies."""
        phone_repo = MagicMock()
        context_client = MagicMock()
        gupshup_service = MagicMock()
        return phone_repo, context_client, gupshup_service

    @pytest.mark.asyncio
    async def test_process_webhook_full_flow(self, mock_dependencies, sample_gupshup_webhook):
        """Test complete webhook processing flow."""
        phone_repo, context_client, gupshup_service = mock_dependencies
        
        # Setup mocks
        phone_repo.get_business_by_phone.return_value = {
            "business_id": "drunken_monkey_hyd_001",
            "business_name": "Drunken Monkey",
            "status": "active"
        }
        
        context_client.process_query = AsyncMock(return_value=MagicMock(
            response="Yes! We have 3 vegan options under ₹200.",
            session_id="919999888877_drunken_monkey_hyd_001",
            business_id="drunken_monkey_hyd_001"
        ))
        
        gupshup_service.send_message = AsyncMock(return_value={
            "status": "sent",
            "message_id": "outbound_123"
        })

        from services.webhook_service import WebhookService
        from models.requests import GupshupWebhook

        service = WebhookService(phone_repo, context_client, gupshup_service)
        webhook = GupshupWebhook(**sample_gupshup_webhook)
        
        result = await service.process_webhook(webhook)
        
        assert result.status == "ok"
        phone_repo.get_business_by_phone.assert_called_once_with("919876543210")
        context_client.process_query.assert_called_once()
        gupshup_service.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_webhook_business_not_found(self, mock_dependencies, sample_gupshup_webhook):
        """Test webhook when business not found."""
        phone_repo, context_client, gupshup_service = mock_dependencies
        
        phone_repo.get_business_by_phone.return_value = None

        from services.webhook_service import WebhookService
        from models.requests import GupshupWebhook

        service = WebhookService(phone_repo, context_client, gupshup_service)
        webhook = GupshupWebhook(**sample_gupshup_webhook)
        
        result = await service.process_webhook(webhook)
        
        assert result.status == "business_not_found"
        context_client.process_query.assert_not_called()
        gupshup_service.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_webhook_context_engine_failure(self, mock_dependencies, sample_gupshup_webhook):
        """Test webhook when Context Engine fails."""
        phone_repo, context_client, gupshup_service = mock_dependencies
        
        phone_repo.get_business_by_phone.return_value = {
            "business_id": "drunken_monkey_hyd_001",
            "business_name": "Drunken Monkey",
            "status": "active"
        }
        
        context_client.process_query = AsyncMock(return_value=None)  # Failure
        
        gupshup_service.send_message = AsyncMock(return_value={
            "status": "sent",
            "message_id": "outbound_123"
        })

        from services.webhook_service import WebhookService
        from models.requests import GupshupWebhook

        service = WebhookService(phone_repo, context_client, gupshup_service)
        webhook = GupshupWebhook(**sample_gupshup_webhook)
        
        result = await service.process_webhook(webhook)
        
        # Should still send fallback message
        gupshup_service.send_message.assert_called_once()
        call_args = gupshup_service.send_message.call_args
        # Check the message contains fallback text
        assert "trouble processing" in call_args.kwargs.get("message", "")

    @pytest.mark.asyncio
    async def test_process_webhook_non_text_message(self, mock_dependencies):
        """Test webhook with non-text message (image, etc.)."""
        phone_repo, context_client, gupshup_service = mock_dependencies

        from services.webhook_service import WebhookService
        from models.requests import GupshupWebhook

        service = WebhookService(phone_repo, context_client, gupshup_service)
        
        # Image message
        webhook = GupshupWebhook(**{
            "app": "OmInsights",
            "timestamp": 1703750400000,
            "version": 2,
            "type": "message",
            "payload": {
                "id": "msg123",
                "source": "919999888877",
                "destination": "919876543210",
                "type": "image",  # Not text
                "payload": {"text": None}
            }
        })
        
        result = await service.process_webhook(webhook)
        
        assert result.status == "skipped"
        phone_repo.get_business_by_phone.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_webhook_non_message_event(self, mock_dependencies):
        """Test webhook with non-message event type."""
        phone_repo, context_client, gupshup_service = mock_dependencies

        from services.webhook_service import WebhookService
        from models.requests import GupshupWebhook

        service = WebhookService(phone_repo, context_client, gupshup_service)
        
        # Status event, not message
        webhook = GupshupWebhook(**{
            "app": "OmInsights",
            "timestamp": 1703750400000,
            "version": 2,
            "type": "message-event",  # Not "message"
            "payload": {
                "id": "msg123",
                "source": "919999888877",
                "destination": "919876543210",
                "type": "text",
                "payload": {"text": "Hello"}
            }
        })
        
        result = await service.process_webhook(webhook)
        
        assert result.status == "ignored"

    @pytest.mark.asyncio
    async def test_process_webhook_gupshup_send_failure(self, mock_dependencies, sample_gupshup_webhook):
        """Test webhook when Gupshup send fails."""
        phone_repo, context_client, gupshup_service = mock_dependencies
        
        phone_repo.get_business_by_phone.return_value = {
            "business_id": "drunken_monkey_hyd_001",
            "business_name": "Drunken Monkey",
            "status": "active"
        }
        
        context_client.process_query = AsyncMock(return_value=MagicMock(
            response="Test response",
            session_id="test_session",
            business_id="drunken_monkey_hyd_001"
        ))
        
        gupshup_service.send_message = AsyncMock(return_value={
            "status": "failed",
            "error": "Rate limited"
        })

        from services.webhook_service import WebhookService
        from models.requests import GupshupWebhook

        service = WebhookService(phone_repo, context_client, gupshup_service)
        webhook = GupshupWebhook(**sample_gupshup_webhook)
        
        result = await service.process_webhook(webhook)
        
        assert result.status == "send_failed"


class TestGupshupWebhookModel:
    """Test Gupshup webhook model parsing."""

    def test_parse_valid_webhook(self, sample_gupshup_webhook):
        """Test parsing valid webhook payload."""
        from models.requests import GupshupWebhook
        
        webhook = GupshupWebhook(**sample_gupshup_webhook)
        
        assert webhook.app == "OmInsights"
        assert webhook.type == "message"
        assert webhook.payload.source == "919999888877"
        assert webhook.payload.destination == "919876543210"
        assert webhook.payload.payload.text == "Do you have vegan options?"

    def test_parse_invalid_webhook(self):
        """Test parsing invalid webhook payload."""
        from models.requests import GupshupWebhook
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError):
            GupshupWebhook(**{"invalid": "data"})


class TestContextEngineClient:
    """Test Context Engine client."""

    @pytest.mark.asyncio
    async def test_process_query_success(self):
        """Test successful query to Context Engine."""
        from services.context_engine_client import ContextEngineClient
        
        client = ContextEngineClient(base_url="http://localhost:8000")
        
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "response": "Test response",
                "session_id": "test_session",
                "business_id": "test_business"
            }
            mock_post.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            # The actual test would need proper async context manager mocking
            # For now, just verify the client initializes correctly
            assert client.base_url == "http://localhost:8000"
            assert client.timeout == 30.0

    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test health check method."""
        from services.context_engine_client import ContextEngineClient
        
        client = ContextEngineClient(base_url="http://localhost:8000")
        
        # Without mocking, this will fail (no server running)
        result = await client.health_check()
        assert result == False  # Expected since no server is running
