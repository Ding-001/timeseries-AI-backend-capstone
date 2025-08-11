import pytest
from unittest.mock import patch, Mock, AsyncMock
from fastapi.testclient import TestClient
from fastapi import status
from app.main import app
from app.models import User


client = TestClient(app)


class TestQuestionAPI:
    """Test the question API endpoint"""

    @patch('app.api.routes.question.get_current_active_user')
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
        """Test successful question asking with chat intent"""
        
        # Mock user and database
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db
        
        # Mock conversation history
        mock_crud.get_chat_history_by_user.return_value = []
        
        # Mock the pipeline
        mock_enhance_question.return_value = "Enhanced question"
        mock_normalize_metrics.return_value = "Normalized question"
        mock_classify_intent.return_value = "chat"
        mock_rag_retrieve.return_value = ["Some context"]
        
        # Mock final answer generation
        with patch('app.api.routes.question.get_final_answer') as mock_get_final_answer:
            mock_get_final_answer.return_value = "This is the answer"
            
            # Mock QA storage
            with patch('app.api.routes.question.store_qa_pair'):
                with patch('app.api.routes.question.crud.create_chat_history'):
                    
                    request_data = {
                        "question": "What is indoor air quality?",
                        "file_id": 1
                    }
                    
                    response = client.post("/api/v1/question/ask", json=request_data)
                    
                    assert response.status_code == 200
                    data = response.json()
                    assert data["answer"] == "This is the answer"
                    assert data["question"] == "What is indoor air quality?"
                    assert data["model_used"] == "gpt-4o"

    @patch('app.api.routes.question.get_current_active_user')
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
        """Test successful question asking with SQL intent"""
        
        # Setup mocks
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db
        
        # Mock pipeline
        mock_crud.get_chat_history_by_user.return_value = []
        mock_enhance_question.return_value = "Enhanced question"
        mock_normalize_metrics.return_value = "What is average CO2 in room A101?"
        mock_classify_intent.return_value = "sql"
        mock_rag_retrieve.return_value = ["Some context"]
        
        # Mock SQL generation and execution
        mock_generate_sql.return_value = "SELECT AVG(value) FROM iaq_fact_v2 WHERE metric='CO2'"
        mock_execute_sql.return_value = [{"avg": 450.5}]
        
        # Mock timezone processing
        with patch('app.api.routes.question.process_sql_result_timezone') as mock_process_timezone:
            mock_process_timezone.return_value = [{"avg": 450.5}]
            
            # Mock final answer generation
            with patch('app.api.routes.question.get_final_answer') as mock_get_final_answer:
                mock_get_final_answer.return_value = "The average CO2 level is 450.5 ppm"
                
                # Mock storage
                with patch('app.api.routes.question.store_qa_pair'):
                    with patch('app.api.routes.question.crud.create_chat_history'):
                        
                        request_data = {
                            "question": "What is the average CO2 in room A101?",
                            "file_id": 1
                        }
                        
                        response = client.post("/api/v1/question/ask", json=request_data)
                        
                        assert response.status_code == 200
                        data = response.json()
                        assert "CO2" in data["answer"]
                        assert mock_generate_sql.called
                        assert mock_execute_sql.called

    @patch('app.api.routes.question.get_current_active_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    @patch('app.api.routes.question.enhance_question_with_history')
    @patch('app.api.routes.question.normalize_metrics_with_llm')
    @patch('app.api.routes.question.classify_intent')
    def test_ask_question_predict_intent_success(
        self,
        mock_classify_intent, 
        mock_normalize_metrics,
        mock_enhance_question,
        mock_crud,
        mock_get_db,
        mock_get_current_user
    ):
        """Test successful question asking with predict intent"""
        
        # Setup mocks
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db
        
        # Mock pipeline
        mock_crud.get_chat_history_by_user.return_value = []
        mock_enhance_question.return_value = "Enhanced question"
        mock_normalize_metrics.return_value = "Predict tomorrow's CO2"
        mock_classify_intent.return_value = "predict"
        
        # Mock prediction
        with patch('app.api.routes.question.predict_iaq_with_historical_data') as mock_predict:
            mock_predict.return_value = {"predictions": {"CO2": [450, 460, 470]}}
            
            # Mock storage
            with patch('app.api.routes.question.store_qa_pair'):
                with patch('app.api.routes.question.crud.create_chat_history'):
                    
                    request_data = {
                        "question": "Predict tomorrow's CO2 levels",
                        "file_id": 1
                    }
                    
                    response = client.post("/api/v1/question/ask", json=request_data)
                    
                    assert response.status_code == 200
                    data = response.json()
                    assert mock_predict.called

    @patch('app.api.routes.question.get_current_active_user')
    @patch('app.api.routes.question.get_db')
    def test_ask_question_missing_fields(self, mock_get_db, mock_get_current_user):
        """Test request validation for missing fields"""
        
        mock_user = Mock(spec=User)
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db
        
        # Test missing question
        response = client.post("/api/v1/question/ask", json={"file_id": 1})
        assert response.status_code == 422
        
        # Test missing file_id
        response = client.post("/api/v1/question/ask", json={"question": "test"})
        assert response.status_code == 422

    def test_ask_question_unauthenticated(self):
        """Test that unauthenticated requests are rejected"""
        request_data = {
            "question": "What is the temperature?",
            "file_id": 1
        }
        
        response = client.post("/api/v1/question/ask", json=request_data)
        assert response.status_code in [401, 403]

    @patch('app.api.routes.question.get_current_active_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    def test_ask_question_with_custom_model(self, mock_crud, mock_get_db, mock_get_current_user):
        """Test using custom model parameter"""
        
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
                                    
                                    response = client.post("/api/v1/question/ask", json=request_data)
                                    
                                    assert response.status_code == 200
                                    data = response.json()
                                    assert data["model_used"] == "gpt-3.5-turbo"
                                    
                                    # Verify custom model was passed to functions
                                    mock_normalize.assert_called_with("enhanced", model="gpt-3.5-turbo")
                                    mock_classify.assert_called_with("normalized", model="gpt-3.5-turbo")

    @patch('app.api.routes.question.get_current_active_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    @patch('app.api.routes.question.enhance_question_with_history')
    def test_ask_question_error_handling(self, mock_enhance, mock_crud, mock_get_db, mock_get_current_user):
        """Test error handling in the question pipeline"""
        
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db
        
        mock_crud.get_chat_history_by_user.return_value = []
        
        # Mock an error in the pipeline
        mock_enhance.side_effect = Exception("Pipeline error")
        
        request_data = {
            "question": "Test question",
            "file_id": 1
        }
        
        response = client.post("/api/v1/question/ask", json=request_data)
        
        # Should return 500 error with error message
        assert response.status_code == 500
        data = response.json()
        assert "error" in data
        assert "Pipeline error" in data["error"]

    @patch('app.api.routes.question.get_current_active_user')
    @patch('app.api.routes.question.get_db')
    @patch('app.api.routes.question.crud')
    def test_conversation_history_integration(self, mock_crud, mock_get_db, mock_get_current_user):
        """Test that conversation history is properly retrieved and used"""
        
        mock_user = Mock(spec=User)
        mock_user.id = 123
        mock_get_current_user.return_value = mock_user
        mock_db = Mock()
        mock_get_db.return_value = mock_db
        
        # Mock conversation history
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
                                    
                                    response = client.post("/api/v1/question/ask", json=request_data)
                                    
                                    # Verify history was retrieved with correct parameters
                                    mock_crud.get_chat_history_by_user.assert_called_with(
                                        session=mock_db,
                                        user_id=123,
                                        limit=10
                                    )
                                    
                                    # Verify enhance function was called with user_id and db
                                    mock_enhance.assert_called_with("Current question", 123, mock_db)