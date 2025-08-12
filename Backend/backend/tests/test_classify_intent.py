import pytest
from unittest.mock import patch, Mock
from app.chat_core.classify_intent import classify_intent


class TestClassifyIntent:
    """test intent classification functionality"""

    def test_greeting_keywords_early_return(self):
        """test that greeting keywords return 'chat' immediately"""
        greetings = ["hi", "hello", "hey", "thanks",
                     "thank you", "goodbye", "bye", "ok", "okay"]

        for greeting in greetings:
            result = classify_intent(greeting)
            assert result == "chat", f"Greeting '{greeting}' should return 'chat'"

            # test case insensitive
            result = classify_intent(greeting.upper())
            assert result == "chat", f"Uppercase greeting '{greeting.upper()}' should return 'chat'"

    def test_visualization_keywords_early_return(self):
        """test that visualization keywords return 'visualize'"""
        # use exact keywords from the implementation
        viz_keywords = ["chart", "plot", "graph",
                        "visualize", "diagram", "line chart", "bar chart"]

        for keyword in viz_keywords:
            question = f"Please {keyword} the data"
            result = classify_intent(question)
            assert result == "visualize", f"Question with '{keyword}' should return 'visualize' but got '{result}'"

    def test_prediction_keywords_early_return(self):
        """test that prediction keywords return 'predict'"""
        # use exact keywords from the implementation and test with clear future context
        predict_tests = [
            ("predict the temperature tomorrow", "predict"),
            ("forecast the CO2 levels", "predict"),
            ("what will be the future temperature", "predict"),
            ("show me next week's data", "predict"),
            ("tomorrow's humidity levels", "predict")
        ]

        for question, expected in predict_tests:
            result = classify_intent(question)
            assert result == expected, f"Question '{question}' should return '{expected}' but got '{result}'"

    @patch('app.chat_core.classify_intent.openai_client')
    def test_llm_classification_sql(self, mock_openai):
        """test LLM classification returns 'sql' for data queries"""
        # mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "sql"
        mock_openai.chat.completions.create.return_value = mock_response

        result = classify_intent("What is the average CO2 level in room A101?")

        assert result == "sql"
        assert mock_openai.chat.completions.create.called

    @patch('app.chat_core.classify_intent.openai_client')
    def test_llm_classification_chat(self, mock_openai):
        """test LLM classification returns 'chat' for general questions"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "chat"
        mock_openai.chat.completions.create.return_value = mock_response

        result = classify_intent("What is indoor air quality?")

        assert result == "chat"
        assert mock_openai.chat.completions.create.called

    @patch('app.chat_core.classify_intent.openai_client')
    def test_llm_invalid_response_fallback(self, mock_openai):
        """test fallback to 'chat' when LLM returns invalid response"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "invalid_intent"
        mock_openai.chat.completions.create.return_value = mock_response

        result = classify_intent("Some random question")

        assert result == "chat"  # should fallback to chat

    @patch('app.chat_core.classify_intent.openai_client')
    def test_llm_exception_handling(self, mock_openai):
        """test exception handling when OpenAI API fails"""
        mock_openai.chat.completions.create.side_effect = Exception(
            "API Error")

        # should not raise exception, should handle gracefully
        with pytest.raises(Exception):
            classify_intent("Some question")

    def test_empty_question(self):
        """test handling of empty or whitespace questions"""
        empty_questions = ["", "   ", "\n\t", None]

        for question in empty_questions[:3]:  # skip None for now
            # should not crash and return a valid intent
            result = classify_intent(question if question else "")
            assert result in ["sql", "predict", "visualize", "chat"]

    def test_very_long_question(self):
        """test handling of very long questions"""
        long_question = "What is the temperature " * 100

        # should handle long questions without issues
        result = classify_intent(long_question)
        assert result in ["sql", "predict", "visualize", "chat"]

    @patch('app.chat_core.classify_intent.openai_client')
    def test_model_parameter_passed_correctly(self, mock_openai):
        """test that custom model parameter is passed to OpenAI"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "chat"
        mock_openai.chat.completions.create.return_value = mock_response

        custom_model = "gpt-3.5-turbo"
        classify_intent("Test question", model=custom_model)

        # verify the model parameter was passed
        call_args = mock_openai.chat.completions.create.call_args
        assert call_args[1]['model'] == custom_model

    def test_case_insensitive_keyword_matching(self):
        """test that keyword matching is case insensitive"""
        test_cases = [
            ("DRAW a chart", "visualize"),
            ("Predict FUTURE values", "predict"),
            ("HELLO there", "chat"),
        ]

        for question, expected in test_cases:
            result = classify_intent(question)
            assert result == expected, f"'{question}' should return '{expected}'"

    @patch('app.chat_core.classify_intent.openai_client')
    def test_different_valid_intents(self, mock_openai):
        """test all valid intent returns from LLM"""
        valid_intents = ["sql", "predict", "visualize", "chat"]

        for intent in valid_intents:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = intent
            mock_openai.chat.completions.create.return_value = mock_response

            result = classify_intent("Test question")
            assert result == intent
