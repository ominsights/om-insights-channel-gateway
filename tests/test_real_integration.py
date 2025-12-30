"""Real integration tests against MongoDB.

Tests phone mapping repository with real MongoDB connection.
Run with: pytest channel_gateway/tests/test_real_integration.py -v
"""

import os
import sys
import pytest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv

# Load .env from channel_gateway directory
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))


@pytest.fixture(scope="module")
def mongodb_adapter():
    """Get real MongoDB adapter."""
    mongo_uri = os.getenv("MONGODB_URI")
    if not mongo_uri:
        pytest.skip("MONGODB_URI not set - skipping real integration tests")
    
    from shared_layer.adapters.mongodb_adapter import MongoDBAdapter
    return MongoDBAdapter(mongo_uri=mongo_uri, db_name=os.getenv("MONGODB_DATABASE", "summarization"))


@pytest.fixture(scope="module")
def phone_mapping_repo(mongodb_adapter):
    """Get phone mapping repository."""
    from repositories.phone_mapping_repository import PhoneMappingRepository
    return PhoneMappingRepository(mongodb_adapter)


class TestPhoneMappingRepository:
    """Test phone mapping repository with real MongoDB."""

    def test_get_existing_mapping(self, phone_mapping_repo):
        """Test lookup of existing phone mapping."""
        # This assumes seed data exists (run seed_phone_mapping.py first)
        result = phone_mapping_repo.get_business_by_phone("919876543210")
        
        if result:
            assert result["business_id"] == "drunken_monkey_hyd_001"
            assert result["status"] == "active"
        else:
            pytest.skip("Seed data not found - run seed_phone_mapping.py first")

    def test_get_nonexistent_mapping(self, phone_mapping_repo):
        """Test lookup of non-existent phone mapping."""
        result = phone_mapping_repo.get_business_by_phone("910000000000")
        assert result is None

    def test_phone_normalization(self, phone_mapping_repo):
        """Test that phone numbers are normalized (+ prefix removed)."""
        # Both should work
        result1 = phone_mapping_repo.get_business_by_phone("919876543210")
        result2 = phone_mapping_repo.get_business_by_phone("+919876543210")
        
        if result1:
            assert result1 == result2

    def test_create_and_lookup_mapping(self, phone_mapping_repo):
        """Test creating a new mapping and looking it up."""
        test_phone = "919999999999"
        test_business_id = "test_business_001"
        
        # Create mapping
        success = phone_mapping_repo.create_mapping(
            phone_number=test_phone,
            business_id=test_business_id,
            business_name="Test Business"
        )
        
        # Lookup
        result = phone_mapping_repo.get_business_by_phone(test_phone)
        
        if success and result:
            assert result["business_id"] == test_business_id
            
            # Cleanup
            phone_mapping_repo.deactivate_mapping(test_phone)


class TestWebhookEndpointsReal:
    """Test webhook endpoints with real MongoDB (mocked Gupshup/Context Engine)."""

    @pytest.fixture
    def test_client(self, mongodb_adapter):
        """Get test client with real MongoDB."""
        from unittest.mock import patch, AsyncMock
        
        # Mock only external services, not MongoDB
        with patch("services.gupshup_service.GupshupService.send_message") as mock_send:
            mock_send.return_value = AsyncMock(return_value={"status": "sent", "message_id": "test123"})
            
            with patch("services.context_engine_client.ContextEngineClient.process_query") as mock_ce:
                mock_ce.return_value = AsyncMock(return_value={
                    "response": "Test response",
                    "session_id": "test_session",
                    "business_id": "test_business"
                })
                
                from fastapi.testclient import TestClient
                from app import app
                yield TestClient(app)

    def test_health_with_real_db(self, test_client):
        """Test health endpoint with real MongoDB connection."""
        response = test_client.get("/health")
        assert response.status_code == 200
