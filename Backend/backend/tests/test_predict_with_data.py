"""
tests for IAQ prediction
"""

import pytest
from unittest.mock import patch, Mock
from app.chat_core.predict_with_data import (
    predict_iaq_with_historical_data,
    analyze_prediction_question,
    build_prediction_prompt,
    parse_prediction_response,
    enhance_prediction_result
)


class TestPredictWithData:
    """test IAQ prediction functionality"""

    def test_analyze_prediction_question(self):
        """test question analysis extracts room and metric info correctly"""
        test_cases = [
            ("predict tomorrow's CO2 concentration in K-C27-101", "K-C27-101", "CO2"),
            ("predict temperature trend", None, "temp"),
            ("predict humidity in room A101", "A101", "humidity"),
            ("predict occupancy", None, "occupancy"),
            ("predict all IAQ metrics", None, "all")
        ]

        for question, expected_room, expected_metric in test_cases:
            room_info, metrics_info = analyze_prediction_question(question)

            if expected_room:
                assert room_info is not None and len(str(room_info)) > 0

            if expected_metric.lower() == "all":
                expected_metrics = {"temp", "co2", "humidity", "occupancy"}
                actual_metrics = {m.lower() for m in (metrics_info or [])}
                assert expected_metrics.issubset(actual_metrics), \
                    f"Should contain all core metrics. Expected: {expected_metrics}, Got: {actual_metrics}"
            else:
                assert expected_metric.lower() in str(metrics_info).lower(), \
                    f"Metrics info should contain {expected_metric}"

    def test_build_prediction_prompt(self):
        """test prediction prompt building with historical data"""
        historical_data = [
            {"metric": "CO2", "value": 450, "space_identifier": "K-C27-101",
                "timeslot": "2025-01-20 10:00:00"},
            {"metric": "CO2", "value": 480, "space_identifier": "K-C27-101",
                "timeslot": "2025-01-20 11:00:00"},
            {"metric": "Temp1", "value": 22.5, "space_identifier": "K-C27-101",
                "timeslot": "2025-01-20 10:00:00"},
        ]

        question = "predict tomorrow's IAQ metrics in K-C27-101"
        prompt = build_prediction_prompt(question, historical_data)

        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "predict" in prompt.lower()
        assert "CO2" in prompt
        assert "K-C27-101" in prompt
        assert "450" in prompt  # should include historical values

    def test_build_prediction_prompt_empty_data(self):
        """test prompt building with empty historical data"""
        empty_data = []
        question = "predict temperature"

        prompt = build_prediction_prompt(question, empty_data)

        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "predict" in prompt.lower()

    def test_parse_prediction_response_valid_json(self):
        """test parsing valid JSON prediction responses"""
        valid_responses = [
            # clean JSON response
            '{"predictions": {"CO2": {"values": [450, 480, 520]}, "Temp1": {"values": [22.5, 23.1, 22.8]}}}',

            # JSON with extra text
            'Based on analysis, here are predictions: {"predictions": {"CO2": {"values": [450, 480]}, "Humidity": {"values": [55, 58]}}} These are estimates.',
        ]

        for response in valid_responses:
            result = parse_prediction_response(response, "test question")

            assert isinstance(result, dict)
            assert "predictions" in result
            assert len(result["predictions"]) > 0

    def test_parse_prediction_response_invalid_json(self):
        """test parsing invalid prediction responses"""
        invalid_responses = [
            "Cannot generate predictions due to insufficient data.",
            "Error: Invalid request format",
            "",
            "{'invalid': json}",  # invalid JSON syntax
        ]

        for response in invalid_responses:
            result = parse_prediction_response(response, "test question")

            assert isinstance(result, dict)
            # function may have fallback, just check structure
            assert "predictions" in result or "error" in result

    def test_parse_prediction_response_partial_json(self):
        """test parsing responses with malformed JSON"""
        malformed_json = '{"predictions": {"CO2": {"values": [450, 480'  # Missing closing brackets

        result = parse_prediction_response(malformed_json, "test question")

        assert isinstance(result, dict)
        # function may have fallback, just check structure
        assert "predictions" in result or "error" in result

    def test_enhance_prediction_result_success(self):
        """test prediction result enhancement"""
        base_result = {
            "predictions": {
                "CO2": {"values": [450, 480, 520]},
                "Temp1": {"values": [22.5, 23.1, 22.8]}
            }
        }

        historical_data = [
            {"metric": "CO2", "value": 430, "space_identifier": "K-C27-101"},
            {"metric": "Temp1", "value": 22.0, "space_identifier": "K-C27-101"},
        ]

        question = "predict tomorrow's IAQ metrics"
        enhanced = enhance_prediction_result(
            base_result, question, historical_data)

        assert isinstance(enhanced, dict)
        assert "predictions" in enhanced
        # should maintain original prediction structure
        assert enhanced["predictions"]["CO2"]["values"] == [450, 480, 520]

    def test_enhance_prediction_result_with_error(self):
        """test enhancement with error result"""
        error_result = {
            "error": "Unable to parse prediction response",
            "original_response": "Invalid response"
        }

        enhanced = enhance_prediction_result(error_result, "test", [])

        # should return error result unchanged
        assert enhanced == error_result

    @pytest.mark.asyncio
    @patch('app.chat_core.predict_with_data.get_final_answer')
    @patch('app.chat_core.predict_with_data.execute_sql_async')
    async def test_predict_iaq_with_historical_data_success(self, mock_execute_sql, mock_get_final_answer):
        """test full prediction flow with mocked dependencies"""
        # mock SQL execution (historical data retrieval)
        mock_execute_sql.return_value = [
            {"metric": "CO2", "value": 450, "space_identifier": "K-C27-101",
                "timeslot": "2025-01-20T10:00:00"},
            {"metric": "Temp1", "value": 22.5, "space_identifier": "K-C27-101",
                "timeslot": "2025-01-20T11:00:00"},
        ]

        # mock get_final_answer response
        mock_get_final_answer.return_value = '{"predictions": {"CO2": {"values": [470, 490, 510]}, "Temp1": {"values": [23.0, 23.5, 24.0]}}}'

        question = "predict tomorrow's CO2 and temperature in K-C27-101"
        result = await predict_iaq_with_historical_data(question, model="gpt-4o")

        assert isinstance(result, dict)
        assert "predictions" in result
        assert "CO2" in result["predictions"]
        assert "Temp1" in result["predictions"]

        # verify mocks were called
        assert mock_execute_sql.called
        assert mock_get_final_answer.called

    @pytest.mark.asyncio
    @patch('app.chat_core.predict_with_data.execute_sql_async')
    async def test_predict_iaq_database_error(self, mock_execute_sql):
        """test prediction with database error"""
        mock_execute_sql.side_effect = Exception("Database connection failed")

        question = "predict CO2 levels"
        result = await predict_iaq_with_historical_data(question)

        # when database fails, returns default prediction (not error)
        assert isinstance(result, dict)
        assert "predictions" in result
        assert "CO2" in result["predictions"]

    @pytest.mark.asyncio
    @patch('app.chat_core.predict_with_data.get_final_answer')
    @patch('app.chat_core.predict_with_data.execute_sql_async')
    async def test_predict_iaq_openai_error(self, mock_execute_sql, mock_get_final_answer):
        """test prediction with OpenAI API error"""
        mock_execute_sql.return_value = [{"metric": "CO2", "value": 450}]
        mock_get_final_answer.side_effect = Exception("OpenAI API error")

        question = "predict CO2 levels"
        result = await predict_iaq_with_historical_data(question)

        # should return error result instead of raising exception
        assert isinstance(result, dict)
        assert "error" in result
        assert "prediction service temporarily unavailable" in result["error"]

    @pytest.mark.asyncio
    @patch('app.chat_core.predict_with_data.get_final_answer')
    @patch('app.chat_core.predict_with_data.execute_sql_async')
    async def test_predict_iaq_no_historical_data(self, mock_execute_sql, mock_get_final_answer):
        """test prediction when no historical data is available"""
        mock_execute_sql.return_value = []  # no historical data

        question = "predict CO2 levels in new room"
        result = await predict_iaq_with_historical_data(question)

        # when no historical data, should return default prediction
        assert isinstance(result, dict)
        assert "predictions" in result  # should contain default predictions

    def test_various_room_patterns(self):
        """test analysis of different room identifier patterns"""
        test_cases = [
            "predict CO2 in room A101",
            "predict temperature in K-C27-101",
            "predict humidity in G01",
            "predict occupancy in room 201",
        ]

        for question in test_cases:
            room_info, metrics_info = analyze_prediction_question(question)

            # should extract some room information
            assert room_info is not None
            assert len(str(room_info)) > 0

    def test_various_metric_patterns(self):
        """test analysis of different metric name patterns"""
        metric_variations = [
            ("CO2", "predict carbon dioxide levels"),
            ("temp", "predict temp tomorrow"),
            ("humidity", "predict moisture levels"),
            ("occupancy", "predict people count"),
        ]

        for expected_metric, question in metric_variations:
            room_info, metrics_info = analyze_prediction_question(question)

            assert expected_metric.lower() in str(metrics_info).lower()

    def test_complex_prediction_questions(self):
        """test analysis of complex prediction questions"""
        complex_questions = [
            "predict tomorrow's CO2, temperature, and humidity levels in rooms A101 and A102",
            "can you forecast the IAQ metrics for next week in the building",
            "I need predictions for all sensors in K-C27-101 for the next 24 hours",
        ]

        for question in complex_questions:
            room_info, metrics_info = analyze_prediction_question(question)

            # should extract some information without crashing
            assert room_info is not None or metrics_info is not None
