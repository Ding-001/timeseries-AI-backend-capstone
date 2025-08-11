# test IAQ prediction with historical data

import asyncio
import json
from typing import Dict, List

from .predict_with_data import (
    predict_iaq_with_historical_data,
    analyze_prediction_question,
    build_prediction_prompt,
    parse_prediction_response,
    enhance_prediction_result
)


def test_question_analysis():
    """test question analysis"""
    print("=== test question analysis ===")

    test_questions = [
        "predict tomorrow's CO2 concentration in K-C27-101",
        "predict temperature trend",
        "predict humidity",
        "predict occupancy",
        "predict all IAQ metrics"
    ]

    for question in test_questions:
        room_info, metrics_info = analyze_prediction_question(question)
        print(f"question: {question}")
        print(f"room info: {room_info}")
        print(f"metrics info: {metrics_info}")
        print("-" * 30)


def test_prediction_prompt():
    """test prediction prompt building"""
    print("=== test prediction prompt building ===")

    # mock historical data
    historical_data = [
        {"metric": "CO2", "value": 450, "space_identifier": "K-C27-101",
            "timeslot": "2025-01-20 10:00:00"},
        {"metric": "CO2", "value": 480, "space_identifier": "K-C27-101",
            "timeslot": "2025-01-20 11:00:00"},
        {"metric": "CO2", "value": 520, "space_identifier": "K-C27-101",
            "timeslot": "2025-01-20 12:00:00"},
        {"metric": "Temp", "value": 22.5, "space_identifier": "K-C27-101",
            "timeslot": "2025-01-20 10:00:00"},
        {"metric": "Temp", "value": 23.1, "space_identifier": "K-C27-101",
            "timeslot": "2025-01-20 11:00:00"},
        {"metric": "Humidity", "value": 55, "space_identifier": "K-C27-101",
            "timeslot": "2025-01-20 10:00:00"},
        {"metric": "Humidity", "value": 58, "space_identifier": "K-C27-101",
            "timeslot": "2025-01-20 11:00:00"},
    ]

    question = "predict tomorrow's IAQ metrics in K-C27-101"

    prompt = build_prediction_prompt(question, historical_data)
    print("generated prompt:")
    print(prompt)
    print("\n" + "="*50 + "\n")


def test_response_parsing():
    """test response parsing"""
    print("=== test response parsing ===")

    test_responses = [
        # JSON response
        '{"predictions": {"Temp": {"values": [22.5, 23.1, 22.8, 23.5]}, "CO2": {"values": [450, 480, 520, 490]}, "Humidity": {"values": [55, 58, 62, 59]}, "Occupancy": {"values": [12, 15, 18, 14]}}}',

        # response with extra text
        'based on historical data analysis, the prediction results are as follows: {"predictions": {"Temp": {"values": [22.5, 23.1, 22.8, 23.5]}, "CO2": {"values": [450, 480, 520, 490]}, "Humidity": {"values": [55, 58, 62, 59]}, "Occupancy": {"values": [12, 15, 18, 14]}}} These predictions are based on current trends.',

        # invalid response
        'cannot generate predictions.'
    ]

    for i, response in enumerate(test_responses, 1):
        print(f"test response {i}:")
        print(f"original response: {response}")

        result = parse_prediction_response(response, "test question")
        print(
            f"parsed result: {json.dumps(result, indent=2, ensure_ascii=False)}")
        print("-" * 30)


def test_enhance_prediction():
    """test prediction result enhancement"""
    print("=== test prediction result enhancement ===")

    base_result = {
        "predictions": {
            "Temp": {"values": [22.5, 23.1, 22.8, 23.5]},
            "CO2": {"values": [450, 480, 520, 490]},
            "Humidity": {"values": [55, 58, 62, 59]},
            "Occupancy": {"values": [12, 15, 18, 14]}
        }
    }

    historical_data = [
        {"metric": "CO2", "value": 450, "space_identifier": "K-C27-101"},
        {"metric": "Temp", "value": 22.5, "space_identifier": "K-C27-101"},
    ]

    test_questions = [
        "predict tomorrow's IAQ",
        "predict next week's CO2 concentration",
        "predict temperature change this month"
    ]

    for question in test_questions:
        enhanced = enhance_prediction_result(
            base_result, question, historical_data)
        print(f"question: {question}")
        print(
            f"enhanced result: {json.dumps(enhanced, indent=2, ensure_ascii=False)}")
        print("-" * 30)


async def test_full_prediction():
    """test full prediction flow"""
    print("=== test full prediction flow ===")

    test_questions = [
        "predict tomorrow's CO2 concentration in K-C27-101",
        "predict temperature trend",
        "predict all IAQ metrics"
    ]

    for question in test_questions:
        print(f"\ntest question: {question}")
        try:
            result = await predict_iaq_with_historical_data(
                question=question,
                model="gpt-4o"
            )

            print(
                f"prediction result: {json.dumps(result, indent=2, ensure_ascii=False)}")

        except Exception as e:
            print(f"prediction failed: {e}")

        print("-" * 50)


def main():
    """main test function"""
    print("start testing IAQ prediction with historical data...\n")

    # test various components
    test_question_analysis()
    test_prediction_prompt()
    test_response_parsing()
    test_enhance_prediction()

    # test full flow (requires OpenAI API and database)
    print("do you want to test the full prediction flow? (requires OpenAI API and database)")
    response = input("input 'y' to continue: ")
    if response.lower() == 'y':
        asyncio.run(test_full_prediction())

    print("\ntest completed!")


if __name__ == "__main__":
    main()
