import pytest
import uuid
from unittest.mock import Mock
from datetime import datetime
from decimal import Decimal

from sqlmodel import Session
from app.models import User, UserCreate, Item, ItemCreate, IAQFact, IAQFactCreate, ChatHistory


class TestUserCRUD:
    """Test User CRUD operations"""

    def test_get_user_by_email(self):
        """Test get user by email with correct signature"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_user = User(
            email="test@example.com",
            hashed_password="hashed123",
            full_name="Test User"
        )
        mock_session.exec.return_value.first.return_value = mock_user

        result = crud.get_user_by_email(
            session=mock_session, email="test@example.com")
        assert result == mock_user

    def test_create_user(self):
        """Test create user with correct signature"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_user_data = UserCreate(
            email="test@example.com",
            password="testpass123",
            full_name="Test User"
        )

        # Mock the created user
        created_user = User(
            email="test@example.com",
            hashed_password="hashed_password",
            full_name="Test User"
        )

        # Test function exists and has correct signature
        try:
            result = crud.create_user(
                session=mock_session, user_create=mock_user_data)
            # If we get here, the function signature is correct
            assert True
        except TypeError as e:
            # If signature is wrong, we'll get TypeError
            pytest.fail(f"Function signature mismatch: {e}")

    def test_update_user(self):
        """Test update user with correct signature"""
        from app import crud
        from app.models import UserUpdate

        mock_session = Mock(spec=Session)
        mock_user = User(
            email="test@example.com",
            hashed_password="old_hash",
            full_name="Old Name"
        )
        mock_update_data = UserUpdate(full_name="New Name")

        # Test function exists and has correct signature
        try:
            result = crud.update_user(
                session=mock_session, db_user=mock_user, user_in=mock_update_data)
            assert True
        except TypeError as e:
            pytest.fail(f"Function signature mismatch: {e}")


class TestItemCRUD:
    """Test Item CRUD operations"""

    def test_create_item(self):
        """Test create item with correct signature"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_item_data = ItemCreate(
            title="Test Item",
            description="Test Description"
        )
        owner_id = uuid.uuid4()

        # Test function exists and has correct signature
        try:
            result = crud.create_item(
                session=mock_session, item_in=mock_item_data, owner_id=owner_id)
            assert True
        except TypeError as e:
            pytest.fail(f"Function signature mismatch: {e}")


class TestIAQDataCRUD:
    """Test IAQ Data CRUD operations"""

    def test_create_iaq_fact(self):
        """Test create IAQ fact with correct signature"""
        from app import crud

        mock_session = Mock(spec=Session)
        iaq_data = IAQFactCreate(
            ts=datetime.now(),
            building="Building_C27",
            space="Room_001",
            level="Level_1",
            metric="temperature",
            value=Decimal("23.5")
        )

        # Test function exists and has correct signature
        try:
            result = crud.create_iaq_fact(
                session=mock_session, iaq_fact_in=iaq_data)
            assert True
        except TypeError as e:
            pytest.fail(f"Function signature mismatch: {e}")

    def test_get_iaq_facts_by_space(self):
        """Test get IAQ facts by space"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_session.exec.return_value.all.return_value = []

        result = crud.get_iaq_facts_by_space(
            session=mock_session, space="Room_001", limit=10)
        assert isinstance(result, list)

    def test_get_iaq_facts_by_metric(self):
        """Test get IAQ facts by metric"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_session.exec.return_value.all.return_value = []

        result = crud.get_iaq_facts_by_metric(
            session=mock_session, metric="temperature", limit=10)
        assert isinstance(result, list)

    def test_get_iaq_facts_by_time_range(self):
        """Test get IAQ facts by time range"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_session.exec.return_value.all.return_value = []

        start_date = "2023-01-01 00:00:00"
        end_date = "2023-01-02 00:00:00"

        result = crud.get_iaq_facts_by_time_range(
            session=mock_session,
            start_time=start_date,
            end_time=end_date,
            limit=10
        )
        assert isinstance(result, list)


class TestChatHistoryCRUD:
    """Test Chat History CRUD operations"""

    def test_create_chat_history(self):
        """Test create chat history with correct signature"""
        from app import crud

        mock_session = Mock(spec=Session)
        user_id = uuid.uuid4()

        # Test function exists and has correct signature
        try:
            result = crud.create_chat_history(
                session=mock_session,
                user_id=user_id,
                question="Test question?",
                answer="Test answer"
            )
            assert True
        except TypeError as e:
            pytest.fail(f"Function signature mismatch: {e}")

    def test_get_chat_history_by_user(self):
        """Test get chat histories by user"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_session.exec.return_value.all.return_value = []

        user_id = uuid.uuid4()
        result = crud.get_chat_history_by_user(
            session=mock_session,
            user_id=user_id,
            skip=0,
            limit=10
        )
        assert isinstance(result, list)

    def test_delete_chat_history_by_id(self):
        """Test delete chat history by ID"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_session.get.return_value = None  # Simulate not found

        # Should not raise error even if not found
        crud.delete_chat_history_by_id(
            session=mock_session, chat_history_id=999)
        assert True


class TestCRUDErrorHandling:
    """Test CRUD error handling"""

    def test_get_user_by_email_not_found(self):
        """Test get user by email when user not found"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_session.exec.return_value.first.return_value = None

        result = crud.get_user_by_email(
            session=mock_session, email="notfound@example.com")
        assert result is None

    def test_empty_results_handling(self):
        """Test handling of empty query results"""
        from app import crud

        mock_session = Mock(spec=Session)
        mock_session.exec.return_value.all.return_value = []

        result = crud.get_iaq_facts_by_space(
            session=mock_session, space="NonexistentRoom")
        assert result == []
