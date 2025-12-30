"""Dependency injection for Channel Gateway API.

Provides FastAPI dependencies for services and repositories.
Uses shared_layer for MongoDB adapter and logging.
"""

import os
from functools import lru_cache

from shared_layer.adapters.mongodb_adapter import MongoDBAdapter
from shared_layer.logging import StructuredLogger
from shared_layer.exceptions import OmInsightsException
from repositories.phone_mapping_repository import PhoneMappingRepository
from services.gupshup_service import GupshupService
from services.context_engine_client import ContextEngineClient
from services.webhook_service import WebhookService

logger = StructuredLogger.get_logger()


class ConfigurationError(OmInsightsException):
    """Exception for missing or invalid configuration."""
    pass


@lru_cache()
def get_mongodb_adapter() -> MongoDBAdapter:
    """Get MongoDB adapter singleton from shared_layer."""
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("MONGODB_DATABASE", "summarization")
    
    if not mongo_uri:
        raise ConfigurationError(
            message="MONGODB_URI environment variable is required",
            component="dependencies",
            stage="initialization"
        )
    
    logger.info(
        "Initializing MongoDB adapter",
        component="dependencies",
        operation="get_mongodb_adapter",
        database=db_name
    )
    return MongoDBAdapter(mongo_uri=mongo_uri, db_name=db_name)


@lru_cache()
def get_phone_mapping_repo() -> PhoneMappingRepository:
    """Get phone mapping repository singleton."""
    return PhoneMappingRepository(get_mongodb_adapter())


@lru_cache()
def get_gupshup_service() -> GupshupService:
    """Get Gupshup service singleton."""
    api_key = os.getenv("GUPSHUP_API_KEY")
    app_name = os.getenv("GUPSHUP_APP_NAME", "OmInsights")
    
    if not api_key:
        raise ConfigurationError(
            message="GUPSHUP_API_KEY environment variable is required",
            component="dependencies",
            stage="initialization"
        )
    
    logger.info(
        "Initializing Gupshup service",
        component="dependencies",
        operation="get_gupshup_service",
        app_name=app_name
    )
    return GupshupService(api_key=api_key, app_name=app_name)


@lru_cache()
def get_context_engine_client() -> ContextEngineClient:
    """Get Context Engine client singleton."""
    base_url = os.getenv("CONTEXT_ENGINE_URL", "http://localhost:8000")
    timeout = float(os.getenv("CONTEXT_ENGINE_TIMEOUT", "30"))
    
    logger.info(
        "Initializing Context Engine client",
        component="dependencies",
        operation="get_context_engine_client",
        base_url=base_url,
        timeout=timeout
    )
    return ContextEngineClient(base_url=base_url, timeout=timeout)


def get_webhook_service() -> WebhookService:
    """Get webhook service (uses cached dependencies)."""
    return WebhookService(
        phone_mapping_repo=get_phone_mapping_repo(),
        context_engine_client=get_context_engine_client(),
        gupshup_service=get_gupshup_service()
    )
