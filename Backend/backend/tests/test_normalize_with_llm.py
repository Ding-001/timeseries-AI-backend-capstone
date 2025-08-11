import pytest
from unittest.mock import patch, Mock
from app.chat_core.normalize_with_llm import normalize_metrics_with_llm


class TestNormalizeWithLLM:
    """Test metric normalization functionality"""

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_metrics_success(self, mock_openai):
        """Test successful metric normalization"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "What is the average CO2 level in room K-C27-101?"
        mock_openai.chat.completions.create.return_value = mock_response
        
        question = "What's the average carbon dioxide in room A101?"
        result = normalize_metrics_with_llm(question)
        
        assert "CO2" in result
        assert "K-C27-101" in result
        assert mock_openai.chat.completions.create.called

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_metrics_custom_model(self, mock_openai):
        """Test normalization with custom model"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Normalized question"
        mock_openai.chat.completions.create.return_value = mock_response
        
        custom_model = "gpt-3.5-turbo"
        result = normalize_metrics_with_llm("test question", model=custom_model)
        
        # Verify custom model was used
        call_args = mock_openai.chat.completions.create.call_args
        assert call_args[1]['model'] == custom_model
        assert result == "Normalized question"

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_metrics_with_whitespace(self, mock_openai):
        """Test that response whitespace is properly stripped"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "  \n  Normalized question  \n  "
        mock_openai.chat.completions.create.return_value = mock_response
        
        result = normalize_metrics_with_llm("test")
        assert result == "Normalized question"

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_metrics_api_error(self, mock_openai):
        """Test handling of OpenAI API errors"""
        mock_openai.chat.completions.create.side_effect = Exception("API Error")
        
        with pytest.raises(Exception) as exc_info:
            normalize_metrics_with_llm("test question")
        
        assert "API Error" in str(exc_info.value)

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_metrics_empty_response(self, mock_openai):
        """Test handling of empty response"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = ""
        mock_openai.chat.completions.create.return_value = mock_response
        
        result = normalize_metrics_with_llm("test")
        assert result == ""

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_temperature_variations(self, mock_openai):
        """Test normalization of temperature variations"""
        test_cases = [
            ("temperature", "Temp1"),
            ("temp", "Temp1"), 
            ("degrees", "Temp1"),
            ("celsius", "Temp1")
        ]
        
        for input_term, expected in test_cases:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = f"What is the {expected} level?"
            mock_openai.chat.completions.create.return_value = mock_response
            
            question = f"What is the {input_term} level?"
            result = normalize_metrics_with_llm(question)
            
            assert expected in result

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_room_identifier_patterns(self, mock_openai):
        """Test normalization of room identifier patterns"""
        test_cases = [
            ("room A101", "K-C27-101"),
            ("A101", "K-C27-101"),
            ("room G01", "K-C27-G01"),
            ("G01", "K-C27-G01")
        ]
        
        for input_room, expected in test_cases:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = f"CO2 level in {expected}"
            mock_openai.chat.completions.create.return_value = mock_response
            
            question = f"CO2 level in {input_room}"
            result = normalize_metrics_with_llm(question)
            
            assert expected in result

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_co2_variations(self, mock_openai):
        """Test normalization of CO2 variations"""
        variations = [
            "carbon dioxide",
            "co2", 
            "CO2",
            "Co2",
            "carbon-dioxide"
        ]
        
        for variation in variations:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = f"What is the CO2 level?"
            mock_openai.chat.completions.create.return_value = mock_response
            
            question = f"What is the {variation} level?"
            result = normalize_metrics_with_llm(question)
            
            assert "CO2" in result

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_humidity_variations(self, mock_openai):
        """Test normalization of humidity variations"""
        variations = [
            "humidity",
            "moisture",
            "relative humidity",
            "RH"
        ]
        
        for variation in variations:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = f"What is the Humidity level?"
            mock_openai.chat.completions.create.return_value = mock_response
            
            question = f"What is the {variation} level?"
            result = normalize_metrics_with_llm(question)
            
            assert "Humidity" in result

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_occupancy_variations(self, mock_openai):
        """Test normalization of occupancy variations"""
        variations = [
            "occupancy",
            "people count",
            "number of people",
            "occupants",
            "persons"
        ]
        
        for variation in variations:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = f"What is the Occupancy level?"
            mock_openai.chat.completions.create.return_value = mock_response
            
            question = f"What is the {variation}?"
            result = normalize_metrics_with_llm(question)
            
            assert "Occupancy" in result

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_system_prompt_structure(self, mock_openai):
        """Test that system prompt includes proper instructions"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "normalized question"
        mock_openai.chat.completions.create.return_value = mock_response
        
        normalize_metrics_with_llm("test question")
        
        # Get the messages that were sent
        call_args = mock_openai.chat.completions.create.call_args
        messages = call_args[1]['messages']
        
        # Should have system and user messages
        assert len(messages) == 2
        assert messages[0]['role'] == 'system'
        assert messages[1]['role'] == 'user'
        
        # System message should contain normalization instructions
        system_content = messages[0]['content']
        assert "normalize" in system_content.lower()
        assert "metric" in system_content.lower()

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_temperature_zero_for_consistency(self, mock_openai):
        """Test that temperature is set to 0 for consistent results"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "test"
        mock_openai.chat.completions.create.return_value = mock_response
        
        normalize_metrics_with_llm("test")
        
        call_args = mock_openai.chat.completions.create.call_args
        assert call_args[1]['temperature'] == 0

    @patch('app.chat_core.normalize_with_llm.openai_client')
    def test_normalize_complex_question(self, mock_openai):
        """Test normalization of complex questions with multiple metrics"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "What are the average CO2, Temp1, and Humidity levels in K-C27-101 for the last week?"
        mock_openai.chat.completions.create.return_value = mock_response
        
        complex_question = "Show me avg carbon dioxide, temperature, and moisture in room A101 last 7 days"
        result = normalize_metrics_with_llm(complex_question)
        
        assert "CO2" in result
        assert "Temp1" in result  
        assert "Humidity" in result
        assert "K-C27-101" in result