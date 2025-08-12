import pytest
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from app.models import User, Item, IAQFactV2, ChatHistory


class TestUserModel:
    """Test User model"""

    def test_user_creation(self):
        """Test User model creation"""
        user = User(
            email="test@example.com",
            full_name="Test User",
            hashed_password="hashed_password_123"
        )
        assert user.email == "test@example.com"
        assert user.full_name == "Test User"
        assert user.hashed_password == "hashed_password_123"
        assert user.is_active is True
        assert user.is_superuser is False

    def test_user_optional_fields(self):
        """Test User model with optional fields"""
        user = User(
            email="admin@example.com",
            hashed_password="admin_hash",
            is_superuser=True
        )
        assert user.email == "admin@example.com"
        assert user.is_superuser is True
        assert user.full_name is None


class TestItemModel:
    """Test Item model"""

    def test_item_creation(self):
        """Test Item model creation"""
        item = Item(
            title="Test Item",
            description="Test Description",
            owner_id=1
        )
        assert item.title == "Test Item"
        assert item.description == "Test Description"
        assert item.owner_id == 1

    def test_item_optional_description(self):
        """Test Item model without description"""
        item = Item(
            title="Item Without Description",
            owner_id=1
        )
        assert item.title == "Item Without Description"
        assert item.description is None


class TestIAQFactV2Model:
    """Test IAQFactV2 model"""

    def test_iaq_fact_creation(self):
        """Test IAQFactV2 model creation"""
        timestamp = datetime.now(timezone.utc)
        iaq_fact = IAQFactV2(
            timeslot=timestamp,
            space_identifier="Room_A101",
            metric="temperature",
            value=Decimal("23.5")
        )
        assert iaq_fact.timeslot == timestamp
        assert iaq_fact.space_identifier == "Room_A101"
        assert iaq_fact.metric == "temperature"
        assert iaq_fact.value == Decimal("23.5")

    def test_iaq_fact_with_building_info(self):
        """Test IAQFactV2 model with building information"""
        iaq_fact = IAQFactV2(
            timeslot=datetime.now(timezone.utc),
            space_identifier="Room_B102",
            building_identifier="Building_C27",
            level="Level_2",
            metric="humidity",
            value=Decimal("65.2")
        )
        assert iaq_fact.metric == "humidity"
        assert iaq_fact.building_identifier == "Building_C27"
        assert iaq_fact.level == "Level_2"


# Note: IAQWideV2 is defined in ETL module, not in backend models
# This test class has been removed as it's testing ETL models, not backend models


class TestChatHistoryModel:
    """Test ChatHistory model"""

    def test_chat_history_creation(self):
        """Test ChatHistory model creation"""
        user_id = uuid.uuid4()
        chat_history = ChatHistory(
            question="What is the temperature in Room A101?",
            answer="The current temperature in Room A101 is 23.5°C",
            user_id=user_id
        )
        assert chat_history.question == "What is the temperature in Room A101?"
        assert chat_history.answer == "The current temperature in Room A101 is 23.5°C"
        assert chat_history.user_id == user_id

    def test_chat_history_with_short_answer(self):
        """Test ChatHistory model with short answer"""
        chat_history = ChatHistory(
            question="Show me humidity data",
            answer="Here is the humidity data...",
            short_answer="Humidity: 65%",
            user_id=uuid.uuid4()
        )
        assert chat_history.user_id is not None
        assert chat_history.short_answer == "Humidity: 65%"


class TestModelValidation:
    """Test model validation and constraints"""

    def test_user_email_validation(self):
        """Test user email field"""
        user = User(
            email="valid@example.com",
            hashed_password="hash123"
        )
        assert "@" in user.email

    def test_decimal_precision(self):
        """Test decimal field precision"""
        iaq_fact = IAQFactV2(
            timeslot=datetime.now(timezone.utc),
            space_identifier="TEST_ROOM",
            metric="temperature",
            value=Decimal("23.456789")
        )
        # Test that decimal values are properly handled
        assert isinstance(iaq_fact.value, Decimal)
        assert iaq_fact.value == Decimal("23.456789")

    def test_timestamp_handling(self):
        """Test timestamp field handling"""
        now = datetime.now(timezone.utc)
        iaq_fact = IAQFactV2(
            timeslot=now,
            space_identifier="TIME_ROOM",
            metric="test",
            value=Decimal("1.0")
        )
        assert iaq_fact.timeslot == now
        assert isinstance(iaq_fact.timeslot, datetime)
