"""Pytest configuration for channel_gateway tests."""

import os
import sys
import pytest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))


@pytest.fixture
def sample_gupshup_webhook():
    """Sample Gupshup webhook payload."""
    return {
        "app": "OmInsights",
        "timestamp": 1703750400000,
        "version": 2,
        "type": "message",
        "payload": {
            "id": "ABGGFlA5FpafAgo6tHcNmNjXmuSf",
            "source": "919999888877",  # Customer phone
            "destination": "919876543210",  # Business phone (Drunken Monkey)
            "type": "text",
            "payload": {
                "text": "Do you have vegan options?"
            }
        }
    }


@pytest.fixture
def sample_status_webhook():
    """Sample Gupshup status webhook payload."""
    return {
        "app": "OmInsights",
        "timestamp": 1703750500000,
        "version": 2,
        "type": "message-event",
        "payload": {
            "id": "ABGGFlA5FpafAgo6tHcNmNjXmuSf",
            "destination": "919999888877",
            "type": "delivered",
            "payload": {}
        }
    }
