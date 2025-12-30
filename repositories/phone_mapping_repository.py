"""Phone Mapping Repository - MongoDB-based phone to business lookup.

Uses MongoDB phone_mapping collection for phone number → business_id mapping.
This is the critical lookup in the webhook path.
"""

from typing import Optional
from datetime import datetime

from shared_layer.adapters.mongodb_adapter import MongoDBAdapter
from shared_layer.logging import StructuredLogger

logger = StructuredLogger.get_logger()

COLLECTION_NAME = "phone_mapping"


class PhoneMappingRepository:
    """Repository for phone number to business mapping lookups."""

    def __init__(self, mongodb_adapter: MongoDBAdapter):
        self.db = mongodb_adapter
        self._ensure_indexes()

    def _ensure_indexes(self):
        """Ensure required indexes exist."""
        self.db.ensure_collection_exists(
            COLLECTION_NAME,
            indexes=[
                {"keys": [("phone_number", 1)], "unique": True},
                {"keys": [("business_id", 1)], "unique": False},
            ]
        )

    def get_business_by_phone(self, phone_number: str) -> Optional[dict]:
        """
        Lookup business_id by WhatsApp phone number.
        
        Args:
            phone_number: Business WhatsApp number (e.g., "919876543210")
            
        Returns:
            Dict with business_id, business_name, status or None if not found
        """
        # Normalize phone number (remove + prefix if present)
        normalized = phone_number.lstrip("+")
        
        result = self.db.find_one(
            COLLECTION_NAME,
            {"phone_number": normalized, "status": "active"}
        )
        
        if result:
            logger.info(
                "Phone mapping found",
                component="PhoneMappingRepository",
                operation="get_business_by_phone",
                phone_number=normalized[:4] + "****",  # Mask for privacy
                business_id=result.get("business_id")
            )
        else:
            logger.warning(
                "Phone mapping not found",
                component="PhoneMappingRepository",
                operation="get_business_by_phone",
                phone_number=normalized[:4] + "****"
            )
        
        return result

    def create_mapping(
        self,
        phone_number: str,
        business_id: str,
        business_name: str,
        gupshup_app_id: Optional[str] = None
    ) -> bool:
        """
        Create a new phone to business mapping.
        
        Args:
            phone_number: Business WhatsApp number
            business_id: Business identifier
            business_name: Business display name
            gupshup_app_id: Optional Gupshup app identifier
            
        Returns:
            True if created successfully
        """
        normalized = phone_number.lstrip("+")
        
        doc = {
            "phone_number": normalized,
            "business_id": business_id,
            "business_name": business_name,
            "gupshup_app_id": gupshup_app_id,
            "status": "active",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        result = self.db.insert_one(COLLECTION_NAME, doc)
        
        if result:
            logger.info(
                "Phone mapping created",
                component="PhoneMappingRepository",
                operation="create_mapping",
                business_id=business_id
            )
            return True
        return False

    def deactivate_mapping(self, phone_number: str) -> bool:
        """Deactivate a phone mapping (soft delete)."""
        normalized = phone_number.lstrip("+")
        
        return self.db.update_one(
            COLLECTION_NAME,
            {"phone_number": normalized},
            {"status": "inactive", "updated_at": datetime.utcnow()},
            upsert=False
        )
