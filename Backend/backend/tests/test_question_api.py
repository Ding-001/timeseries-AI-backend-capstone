import pytest
from unittest.mock import patch, Mock, AsyncMock
from fastapi.testclient import TestClient
from fastapi import status
from app.main import app
from app.api.deps import get_current_user, get_db
from app.models import User


client = TestClient(app)


class TestQuestionAPI:
    """test the question API endpoint"""

    @patch('app.api.routes.question.get_current_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    @patch('app.api.routes.question.enhance_question_with_history')
    @patch('app.api.routes.question.normalize_metrics_with_llm')
    @patch('app.api.routes.question.classify_intent')
    @patch('app.api.routes.question.rag_retrieve')
    def test_ask_question_chat_intent_success(
        self,
        mock_rag_retrieve,
        mock_classify_intent,
        mock_normalize_metrics,
        mock_enhance_question,
        mock_crud,
        mock_get_db,
        mock_get_current_user
    ):
        """test successful question asking with chat intent"""

        # mock user and database
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        # mock conversation history
        mock_crud.get_chat_history_by_user.return_value = []

        # mock the pipeline
        mock_enhance_question.return_value = "Enhanced question"
        mock_normalize_metrics.return_value = "Normalized question"
        mock_classify_intent.return_value = "chat"
        mock_rag_retrieve.return_value = ["Some context"]

        # mock final answer generation
        with patch('app.api.routes.question.get_final_answer') as mock_get_final_answer:
            mock_get_final_answer.return_value = "This is the answer"

            # mock QA storage
            with patch('app.api.routes.question.store_qa_pair'):
                with patch('app.api.routes.question.crud.create_chat_history'):

                    request_data = {
                        "question": "What is indoor air quality?",
                        "file_id": 1
                    }

                    headers = {"Authorization": "Bearer test-token"}
                    app.dependency_overrides[get_current_user] = lambda: mock_user
                    app.dependency_overrides[get_db] = lambda: mock_db
                    try:
                        response = client.post(
                            "/api/v1/question/ask", json=request_data, headers=headers)
                    finally:
                        app.dependency_overrides.clear()

                    assert response.status_code == 200
                    data = response.json()
                    assert data["answer"] == "This is the answer"
                    assert data["question"] == "What is indoor air quality?"
                    assert data["model_used"] == "gpt-4o"

    @patch('app.api.routes.question.get_current_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    @patch('app.api.routes.question.enhance_question_with_history')
    @patch('app.api.routes.question.normalize_metrics_with_llm')
    @patch('app.api.routes.question.classify_intent')
    @patch('app.api.routes.question.rag_retrieve')
    @patch('app.api.routes.question.generate_sql')
    @patch('app.api.routes.question.execute_sql_async')
    def test_ask_question_sql_intent_success(
        self,
        mock_execute_sql,
        mock_generate_sql,
        mock_rag_retrieve,
        mock_classify_intent,
        mock_normalize_metrics,
        mock_enhance_question,
        mock_crud,
        mock_get_db,
        mock_get_current_user
    ):
        """test successful question asking with SQL intent"""

        # setup mocks
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        # mock pipeline
        mock_crud.get_chat_history_by_user.return_value = []
        mock_enhance_question.return_value = "Enhanced question"
        mock_normalize_metrics.return_value = "What is average CO2 in room A101?"
        mock_classify_intent.return_value = "sql"
        mock_rag_retrieve.return_value = ["Some context"]

        # mock SQL generation and execution
        mock_generate_sql.return_value = "SELECT AVG(value) FROM iaq_fact_v2 WHERE metric='CO2'"
        mock_execute_sql.return_value = [{"avg": 450.5}]

        # mock timezone processing
        with patch('app.api.routes.question.process_sql_result_timezone') as mock_process_timezone:
            mock_process_timezone.return_value = [{"avg": 450.5}]

            # mock final answer generation
            with patch('app.api.routes.question.get_final_answer') as mock_get_final_answer:
                mock_get_final_answer.return_value = "The average CO2 level is 450.5 ppm"

                # mock storage
                with patch('app.api.routes.question.store_qa_pair'):
                    with patch('app.api.routes.question.crud.create_chat_history'):

                        request_data = {
                            "question": "What is the average CO2 in room A101?",
                            "file_id": 1
                        }

                        headers = {"Authorization": "Bearer test-token"}
                        app.dependency_overrides[get_current_user] = lambda: mock_user
                        app.dependency_overrides[get_db] = lambda: mock_db
                        try:
                            response = client.post(
                                "/api/v1/question/ask", json=request_data, headers=headers)
                        finally:
                            app.dependency_overrides.clear()

                        assert response.status_code == 200
                        data = response.json()
                        assert "CO2" in data["answer"]
                        assert mock_generate_sql.called
                        assert mock_execute_sql.called

    @patch('app.api.routes.question.get_current_user')
    @patch('app.api.routes.question.get_db')
    def test_ask_question_missing_fields(self, mock_get_db, mock_get_current_user):
        """test request validation for missing fields"""

        mock_user = Mock(spec=User)
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        # test missing question
        headers = {"Authorization": "Bearer test-token"}
        app.dependency_overrides[get_current_user] = lambda: mock_user
        app.dependency_overrides[get_db] = lambda: mock_db
        try:
            response = client.post(
                "/api/v1/question/ask", json={"file_id": 1}, headers=headers)
            assert response.status_code == 422

            # test missing file_id
            response = client.post(
                "/api/v1/question/ask", json={"question": "test"}, headers=headers)
            assert response.status_code == 422
        finally:
            app.dependency_overrides.clear()

    def test_ask_question_unauthenticated(self):
        """test that unauthenticated requests are rejected"""
        request_data = {
            "question": "What is the temperature?",
            "file_id": 1
        }

        response = client.post("/api/v1/question/ask", json=request_data)
        assert response.status_code in [401, 403]

    @patch('app.api.routes.question.get_current_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    def test_ask_question_with_custom_model(self, mock_crud, mock_get_db, mock_get_current_user):
        """test using custom model parameter"""

        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_crud.get_chat_history_by_user.return_value = []

        with patch('app.api.routes.question.enhance_question_with_history') as mock_enhance:
            mock_enhance.return_value = "enhanced"

            with patch('app.api.routes.question.normalize_metrics_with_llm') as mock_normalize:
                mock_normalize.return_value = "normalized"

                with patch('app.api.routes.question.classify_intent') as mock_classify:
                    mock_classify.return_value = "chat"

                    with patch('app.api.routes.question.rag_retrieve'):
                        with patch('app.api.routes.question.get_final_answer') as mock_final:
                            mock_final.return_value = "answer"

                            with patch('app.api.routes.question.store_qa_pair'):
                                with patch('app.api.routes.question.crud.create_chat_history'):

                                    request_data = {
                                        "question": "Test question",
                                        "file_id": 1,
                                        "model": "gpt-3.5-turbo"
                                    }

                                    headers = {
                                        "Authorization": "Bearer test-token"}
                                    app.dependency_overrides[get_current_user] = lambda: mock_user
                                    app.dependency_overrides[get_db] = lambda: mock_db
                                    try:
                                        response = client.post(
                                            "/api/v1/question/ask", json=request_data, headers=headers)
                                    finally:
                                        app.dependency_overrides.clear()

                                    assert response.status_code == 200
                                    data = response.json()
                                    assert data["model_used"] == "gpt-3.5-turbo"

                                    # verify custom model was passed to functions
                                    mock_normalize.assert_called_with(
                                        "enhanced", model="gpt-3.5-turbo")
                                    mock_classify.assert_called_with(
                                        "normalized", model="gpt-3.5-turbo")

    @patch('app.api.routes.question.get_current_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    @patch('app.api.routes.question.enhance_question_with_history')
    def test_ask_question_error_handling(self, mock_enhance, mock_crud, mock_get_db, mock_get_current_user):
        """test error handling in the question pipeline"""

        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_crud.get_chat_history_by_user.return_value = []

        # mock an error in the pipeline
        mock_enhance.side_effect = Exception("Pipeline error")

        request_data = {
            "question": "Test question",
            "file_id": 1
        }

        headers = {"Authorization": "Bearer test-token"}
        app.dependency_overrides[get_current_user] = lambda: mock_user
        app.dependency_overrides[get_db] = lambda: mock_db
        try:
            response = client.post(
                "/api/v1/question/ask", json=request_data, headers=headers)
        finally:
            app.dependency_overrides.clear()

        # should return 500 error with error message
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        assert "Pipeline error" in data["detail"]

    @patch('app.api.routes.question.get_current_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    def test_conversation_history_integration(self, mock_crud, mock_get_db, mock_get_current_user):
        """test that conversation history is properly retrieved and used"""

        mock_user = Mock(spec=User)
        mock_user.id = 123
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        # mock conversation history
        mock_history = Mock()
        mock_history.question = "Previous question"
        mock_history.answer = "Previous answer"
        mock_history.created_at.isoformat.return_value = "2025-01-01T10:00:00"
        mock_crud.get_chat_history_by_user.return_value = [mock_history]

        with patch('app.api.routes.question.enhance_question_with_history') as mock_enhance:
            mock_enhance.return_value = "enhanced"

            with patch('app.api.routes.question.normalize_metrics_with_llm'):
                with patch('app.api.routes.question.classify_intent'):
                    with patch('app.api.routes.question.rag_retrieve'):
                        with patch('app.api.routes.question.get_final_answer'):
                            with patch('app.api.routes.question.store_qa_pair'):
                                with patch('app.api.routes.question.crud.create_chat_history'):

                                    request_data = {
                                        "question": "Current question",
                                        "file_id": 1
                                    }

                                    headers = {
                                        "Authorization": "Bearer test-token"}
                                    app.dependency_overrides[get_current_user] = lambda: mock_user
                                    app.dependency_overrides[get_db] = lambda: mock_db
                                    try:
                                        response = client.post(
                                            "/api/v1/question/ask", json=request_data, headers=headers)
                                    finally:
                                        app.dependency_overrides.clear()

                                    # verify history was retrieved with correct parameters
                                    mock_crud.get_chat_history_by_user.assert_called_with(
                                        session=mock_db,
                                        user_id=123,
                                        skip=0,
                                        limit=10
                                    )

                                    # verify enhance function was called with user_id and db
                                    mock_enhance.assert_called_with(
                                        "Current question", 123, mock_db)
