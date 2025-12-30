"""Seed phone mapping data for testing.

Creates phone_mapping entries in MongoDB for test businesses.
"""

import os
import sys
from datetime import datetime

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv
from shared_layer.adapters.mongodb_adapter import MongoDBAdapter

load_dotenv()

COLLECTION_NAME = "phone_mapping"

# Test phone mappings (business WhatsApp numbers → business_id)
TEST_MAPPINGS = [
    {
        "phone_number": "919876543210",  # Drunken Monkey's WhatsApp
        "business_id": "drunken_monkey_hyd_001",
        "business_name": "Drunken Monkey",
        "gupshup_app_id": "OmInsights",
        "status": "active",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    },
    {
        "phone_number": "919876543211",  # Apollo Clinic's WhatsApp
        "business_id": "apollo_clinic_hyd_001",
        "business_name": "Apollo Clinic",
        "gupshup_app_id": "OmInsights",
        "status": "active",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    },
    {
        "phone_number": "919876543212",  # Urban Salon's WhatsApp
        "business_id": "urban_salon_hyd_001",
        "business_name": "Urban Salon",
        "gupshup_app_id": "OmInsights",
        "status": "active",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    },
]


def seed_phone_mappings():
    """Seed phone mapping collection with test data."""
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("MONGODB_DATABASE", "summarization")
    
    if not mongo_uri:
        print("ERROR: MONGODB_URI environment variable is required")
        sys.exit(1)
    
    print(f"Connecting to MongoDB: {db_name}")
    adapter = MongoDBAdapter(mongo_uri=mongo_uri, db_name=db_name)
    
    # Ensure collection and indexes
    adapter.ensure_collection_exists(
        COLLECTION_NAME,
        indexes=[
            {"keys": [("phone_number", 1)], "unique": True},
            {"keys": [("business_id", 1)], "unique": False},
        ]
    )
    
    print(f"\nSeeding {len(TEST_MAPPINGS)} phone mappings...")
    
    for mapping in TEST_MAPPINGS:
        # Use upsert to avoid duplicates
        result = adapter.update_one(
            COLLECTION_NAME,
            {"phone_number": mapping["phone_number"]},
            mapping,
            upsert=True
        )
        print(f"  ✓ {mapping['business_name']} ({mapping['phone_number']}) → {mapping['business_id']}")
    
    print("\n✅ Phone mapping seed complete!")
    
    # Verify
    print("\nVerifying mappings:")
    for mapping in TEST_MAPPINGS:
        doc = adapter.find_one(COLLECTION_NAME, {"phone_number": mapping["phone_number"]})
        if doc:
            print(f"  ✓ {doc['phone_number']} → {doc['business_id']} (status: {doc['status']})")
        else:
            print(f"  ✗ {mapping['phone_number']} NOT FOUND")


if __name__ == "__main__":
    seed_phone_mappings()
