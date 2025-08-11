import pytest
from unittest.mock import patch, Mock, MagicMock
from app.chat_core.generate_sql import generate_sql


class TestGenerateSQL:
    """Test SQL generation functionality"""

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_generate_sql_success(self, mock_openai_class):
        """Test successful SQL generation"""
        # Mock OpenAI client and response
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "SELECT AVG(value) FROM iaq_fact_v2 WHERE metric = 'CO2' AND space_identifier = 'K-C27-101'"
        mock_client.chat.completions.create.return_value = mock_response
        
        schema = "Table name: iaq_fact_v2\nFields: id, metric, value, space_identifier"
        question = "What is the average CO2 in room K-C27-101?"
        
        result = generate_sql(question, schema)
        
        assert "SELECT" in result.upper()
        assert "AVG(value)" in result
        assert "iaq_fact_v2" in result
        assert "CO2" in result
        assert mock_client.chat.completions.create.called

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_generate_sql_with_custom_model(self, mock_openai_class):
        """Test SQL generation with custom model"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "SELECT * FROM iaq_fact_v2 LIMIT 10"
        mock_client.chat.completions.create.return_value = mock_response
        
        custom_model = "gpt-3.5-turbo"
        result = generate_sql("Show me some data", "schema", model=custom_model)
        
        # Verify custom model was passed
        call_args = mock_client.chat.completions.create.call_args
        assert call_args[1]['model'] == custom_model
        assert result == "SELECT * FROM iaq_fact_v2 LIMIT 10"

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_generate_sql_with_whitespace_response(self, mock_openai_class):
        """Test SQL generation strips whitespace from response"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "\n\n  SELECT * FROM iaq_fact_v2  \n  "
        mock_client.chat.completions.create.return_value = mock_response
        
        result = generate_sql("test", "schema")
        assert result == "SELECT * FROM iaq_fact_v2"

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_generate_sql_openai_api_error(self, mock_openai_class):
        """Test handling of OpenAI API errors"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        # Mock API error
        mock_client.chat.completions.create.side_effect = Exception("API rate limit exceeded")
        
        with pytest.raises(Exception) as exc_info:
            generate_sql("test question", "test schema")
        
        assert "API rate limit exceeded" in str(exc_info.value)

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_generate_sql_empty_response(self, mock_openai_class):
        """Test handling of empty response from OpenAI"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = ""
        mock_client.chat.completions.create.return_value = mock_response
        
        result = generate_sql("test", "schema")
        assert result == ""

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_generate_sql_complex_question(self, mock_openai_class):
        """Test SQL generation for complex questions"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        expected_sql = """
        SELECT 
            space_identifier,
            AVG(CASE WHEN metric = 'CO2' THEN value END) as avg_co2,
            AVG(CASE WHEN metric = 'Temp1' THEN value END) as avg_temp
        FROM iaq_fact_v2 
        WHERE timeslot >= NOW() - INTERVAL '7 days'
        GROUP BY space_identifier
        ORDER BY avg_co2 DESC
        """.strip()
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = expected_sql
        mock_client.chat.completions.create.return_value = mock_response
        
        complex_question = "Show me the average CO2 and temperature by room for the last week, ordered by CO2 levels"
        schema = "iaq_fact_v2 table with columns: space_identifier, metric, value, timeslot"
        
        result = generate_sql(complex_question, schema)
        
        assert "SELECT" in result
        assert "AVG" in result
        assert "GROUP BY" in result
        assert "ORDER BY" in result

    @patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key'})
    @patch('app.chat_core.generate_sql.OpenAI')
    def test_openai_client_initialization(self, mock_openai_class):
        """Test OpenAI client is initialized with API key"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "SELECT 1"
        mock_client.chat.completions.create.return_value = mock_response
        
        generate_sql("test", "schema")
        
        # Verify OpenAI client was initialized with API key
        mock_openai_class.assert_called_with(api_key='test-key')

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_prompt_structure(self, mock_openai_class):
        """Test that the prompt structure is correct"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "SELECT 1"
        mock_client.chat.completions.create.return_value = mock_response
        
        test_schema = "Table: test_table\nColumns: id, name"
        test_question = "Show all records"
        
        generate_sql(test_question, test_schema)
        
        # Get the prompt that was sent
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args[1]['messages']
        
        # Verify prompt structure
        assert len(messages) == 2  # System and user message
        assert messages[0]['role'] == 'system'
        assert messages[1]['role'] == 'user'
        assert test_schema in messages[1]['content']
        assert test_question in messages[1]['content']

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_temperature_setting(self, mock_openai_class):
        """Test that temperature is set to 0 for deterministic results"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "SELECT 1"
        mock_client.chat.completions.create.return_value = mock_response
        
        generate_sql("test", "schema")
        
        call_args = mock_client.chat.completions.create.call_args
        assert call_args[1]['temperature'] == 0

    @patch('app.chat_core.generate_sql.OpenAI')
    def test_sql_injection_prevention_in_prompt(self, mock_openai_class):
        """Test that the prompt includes security guidelines"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "SELECT * FROM iaq_fact_v2"
        mock_client.chat.completions.create.return_value = mock_response
        
        malicious_question = "'; DROP TABLE iaq_fact_v2; --"
        generate_sql(malicious_question, "schema")
        
        # Verify the system prompt includes security guidelines
        call_args = mock_client.chat.completions.create.call_args
        system_message = call_args[1]['messages'][0]['content']
        
        # The system prompt should emphasize SELECT only
        assert "SELECT" in system_message
        assert "PostgreSQL" in system_message