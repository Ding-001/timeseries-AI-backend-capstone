# predict with historical data

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

from .generate_sql import generate_sql
from .execute_sql import execute_sql_async
from .get_final_answer import get_final_answer
from .timezone_utils import process_sql_result_timezone

logger = logging.getLogger(__name__)

# iaq database table schema
IAQ_FACT_SCHEMA = '''
Table name: iaq_fact_v2

Fields:
- id: SERIAL (primary key, auto‑increment)
- timeslot: TIMESTAMP NOT NULL (UTC time, timezone‑naive, accurate to the second; indexed)
- space_identifier: VARCHAR(50) NOT NULL (space identifier like 'K-C27-101' or 'K-C27-G01'; indexed)
- level: VARCHAR(10) (level identifier: LG=lower ground, G=ground, L1=1st floor, L2=2nd floor, etc.)
- building_identifier: VARCHAR(50) (building identifier; can be NULL)
- metric: VARCHAR(50) NOT NULL (exact values: 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy'; indexed)
- value: DECIMAL(10,2) (measurement value)
- kafka_offset: BIGINT (Kafka message offset; can be NULL)
- source: VARCHAR(50) DEFAULT 'kafka' (data source)
- created_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP (insertion timestamp)
- updated_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP (update timestamp)
'''


async def predict_iaq_with_historical_data(
    question: str,
    model: str = "gpt-4o"
) -> Dict[str, Any]:
    """
    predict iaq with historical data

    Args:
        question: user question
        model: OpenAI model name

    Returns:
        predict result dictionary
    """
    try:
        # 1. analyze question, extract room and metrics info
        room_info, metrics_info = analyze_prediction_question(question)

        # 2. generate sql query historical data
        historical_data = await fetch_historical_data(question, room_info, metrics_info, model)

        if not historical_data:
            logger.warning("no historical data, use default prediction")
            return generate_default_prediction(question)

        # 3. build prediction prompt
        prediction_prompt = build_prediction_prompt(question, historical_data)

        # 4. call openai to generate prediction
        try:
            import asyncio
            # sync function in async executor
            loop = asyncio.get_event_loop()
            prediction_response = await asyncio.wait_for(
                loop.run_in_executor(None, get_final_answer,
                                     prediction_prompt, model),
                timeout=30.0  # 30 seconds timeout
            )
        except asyncio.TimeoutError:
            logger.error("OpenAI API call timeout, use default prediction")
            return generate_default_prediction(question)

        # 5. parse prediction result
        predict_result = parse_prediction_response(
            prediction_response, question)

        # 6. enhance prediction result
        enhanced_result = enhance_prediction_result(
            predict_result, question, historical_data)

        logger.info(
            f"prediction completed: {len(historical_data)} historical data")

        return enhanced_result

    except Exception as e:
        logger.error(f"prediction failed: {str(e)}")

        return {
            "error": f"prediction service temporarily unavailable: {str(e)}",
            "predictions": generate_default_prediction(question)["predictions"]
        }


def analyze_prediction_question(question: str) -> tuple[Dict[str, str], List[str]]:
    """
    analyze prediction question, extract room and metrics info
    """
    try:
        room_info = {}
        metrics_info = []

        # extract room info
        import re

        # match K-C27-XXX format room
        room_pattern = r'K-C27-\d{3}'
        room_match = re.search(room_pattern, question)
        if room_match:
            room_info["space_identifier"] = room_match.group()
        else:
            # if no room found, use default room
            room_info["space_identifier"] = "K-C27-102"

        # extract metrics info
        metric_keywords = {
            "temp": "Temp",
            "temperature": "Temp",
            "co2": "CO2",
            "carbon": "CO2",
            "humidity": "Humidity",
            "occupancy": "Occupancy",
            "people": "Occupancy",
            "count": "Occupancy"
        }

        # check each keyword
        for keyword, metric in metric_keywords.items():
            if keyword.lower() in question.lower():
                if metric not in metrics_info:  # avoid duplicate
                    metrics_info.append(metric)

        # if no metrics specified, default predict all metrics
        if not metrics_info:
            metrics_info = ["Temp", "CO2", "Humidity", "Occupancy"]

        logger.info(
            f"analysis result - room: {room_info}, metrics: {metrics_info}")

        return room_info, metrics_info

    except Exception as e:
        logger.error(f"analysis prediction question failed: {str(e)}")
        # return default value
        return {"space_identifier": "K-C27-102"}, ["Temp", "CO2", "Humidity", "Occupancy"]


async def fetch_historical_data(
    question: str,
    room_info: Dict[str, str],
    metrics_info: List[str],
    model: str
) -> Optional[List[Dict]]:
    """
    fetch historical data
    """
    try:
        # build query conditions
        space_filter = ""
        if room_info.get("space_identifier"):
            space_filter = f"AND space_identifier = '{room_info['space_identifier']}'"

        metrics_filter = " OR ".join(
            [f"metric = '{metric}'" for metric in metrics_info])

        # use time aggregation query
        sql_query = f"""
        SELECT 
            metric,
            AVG(value) as value,
            space_identifier,
            DATE_TRUNC('hour', timeslot) as timeslot
        FROM iaq_fact_v2 
        WHERE ({metrics_filter}) {space_filter}
        GROUP BY metric, space_identifier, DATE_TRUNC('hour', timeslot)
        ORDER BY DATE_TRUNC('hour', timeslot) DESC, metric ASC
        LIMIT 72  -- 3 days × 24 hours = 72 records
        """

        logger.info(f"execute aggregation sql query: {sql_query}")
        logger.info(
            f"query room: {room_info.get('space_identifier', 'Unknown')}")
        logger.info(f"query metrics: {metrics_info}")

        # execute sql query
        raw_result = await execute_sql_async(sql_query)

        if raw_result:
            # process timezone
            processed_result = process_sql_result_timezone(raw_result)
            logger.info(
                f"get {len(processed_result)} aggregated historical data")

            # group by metrics
            metrics_count = {}
            for row in processed_result:
                metric = row.get('metric', '')
                if metric:
                    metrics_count[metric] = metrics_count.get(metric, 0) + 1

            logger.info(f"metrics count: {metrics_count}")

            return processed_result
        else:
            logger.warning("sql query return empty result")

            return None

    except Exception as e:
        logger.error(f"fetch historical data failed: {str(e)}")

        return None


def build_prediction_prompt(question: str, historical_data: List[Dict]) -> str:
    """
    build prediction prompt with historical data
    """
    prompt_parts = [
        "You are a professional Indoor Air Quality (IAQ) prediction expert.",
        "Based on the provided historical data, generate predictions for the next 24 hours of IAQ metrics.",
        "",
        f"User question: {question}",
        "",
        "=== Historical Data Analysis ==="
    ]

    # group by metrics and aggregate data
    metrics_data = {}
    for row in historical_data:
        metric = row.get('metric', '')
        value = row.get('value', 0)
        if metric not in metrics_data:
            metrics_data[metric] = []
        metrics_data[metric].append(value)

    # aggregate data for each metric
    for metric, values in metrics_data.items():
        if values:
            # data aggregation: if data points too many, sample
            if len(values) > 100:
                # sampling: keep start, middle, end data points
                sample_size = 100
                step = len(values) // sample_size
                sampled_values = []
                for i in range(0, len(values), step):
                    if len(sampled_values) < sample_size:
                        sampled_values.append(values[i])
                values = sampled_values
                logger.info(
                    f"{metric} data aggregation: {len(values)} sampled points")

            # calculate statistics
            avg_value = sum(values) / len(values)
            max_value = max(values)
            min_value = min(values)
            recent_values = values[:5]  # recent 5 values

            # add time trend analysis (if data points enough)
            if len(values) >= 10:
                # calculate trend: recent 10 values vs early 10 values
                recent_avg = sum(values[:10]) / 10
                early_avg = sum(values[-10:]) / 10
                trend = "increasing" if recent_avg > early_avg else "decreasing" if recent_avg < early_avg else "stable"

                prompt_parts.extend([
                    f"{metric} Metric Analysis:",
                    f"  Average: {avg_value:.2f}",
                    f"  Maximum: {max_value:.2f}",
                    f"  Minimum: {min_value:.2f}",
                    f"  Recent values: {recent_values}",
                    f"  Data points: {len(values)}",
                    f"  Trend: {trend}",
                    ""
                ])
            else:
                prompt_parts.extend([
                    f"{metric} Metric Analysis:",
                    f"  Average: {avg_value:.2f}",
                    f"  Maximum: {max_value:.2f}",
                    f"  Minimum: {min_value:.2f}",
                    f"  Recent values: {recent_values}",
                    f"  Data points: {len(values)}",
                    ""
                ])

    # add prediction instruction
    prompt_parts.extend([
        "=== Prediction Requirements ===",
        "Please analyze the historical data above and predict IAQ metric changes for the next 24 hours.",
        "",
        "Prediction Guidelines:",
        "- CO2: 400-1000ppm is normal range",
        "- Temperature: 18-25°C is comfortable range",
        "- Humidity: 30-70% is normal range",
        "- Occupancy: varies based on room type and time period",
        "",
        "Please return predictions in JSON format:",
        "{",
        '  "predictions": {',
        '    "Temp": {"values": [current, 6h later, 12h later, 24h later]}',
        '    "CO2": {"values": [current, 6h later, 12h later, 24h later]}',
        '    "Humidity": {"values": [current, 6h later, 12h later, 24h later]}',
        '    "Occupancy": {"values": [current, 6h later, 12h later, 24h later]}',
        "  }",
        "}",
        "",
        "Important Notes:",
        "- ALWAYS show variations - never return stable values",
        "- Make predictions interesting and realistic for demonstration",
        "- Consider the trend analysis in your predictions",
        "- Return only JSON format, no additional text"
    ])

    return "\n".join(prompt_parts)


def parse_prediction_response(response: str, question: str) -> Dict[str, Any]:
    """
    parse openai prediction result
    """
    try:
        # extract json part
        start_idx = response.find('{')
        end_idx = response.rfind('}') + 1

        if start_idx != -1 and end_idx > start_idx:
            json_str = response[start_idx:end_idx]
            parsed_result = json.loads(json_str)

            if "predictions" in parsed_result:
                return parsed_result

        # parse failed, use default prediction
        logger.warning(f"parse prediction response failed: {response}")

        return generate_default_prediction(question)

    except Exception as e:
        logger.error(f"parse prediction response failed: {str(e)}")

        return generate_default_prediction(question)


def generate_default_prediction(question: str) -> Dict[str, Any]:
    """
    generate default prediction result
    """
    return {
        "predictions": {
            "Temp": {"values": [22.5, 24.2, 23.8, 22.1]},
            "CO2": {"values": [450, 580, 720, 520]},
            "Humidity": {"values": [55, 68, 72, 58]},
            "Occupancy": {"values": [12, 28, 35, 8]}
        }
    }


def enhance_prediction_result(
    predict_result: Dict[str, Any],
    question: str,
    historical_data: List[Dict]
) -> Dict[str, Any]:
    """
    enhance prediction result, add metadata
    """
    try:
        # add prediction time info
        predict_result["prediction_time"] = datetime.now().isoformat()
        predict_result["prediction_hours"] = 24

        # add data source info
        predict_result["data_source"] = "historical_data"
        predict_result["data_points"] = len(historical_data)

        # data quality check
        if historical_data:
            # check data time range
            timestamps = [row.get('timeslot')
                          for row in historical_data if row.get('timeslot')]
            if timestamps:
                min_time = min(timestamps)
                max_time = max(timestamps)
                predict_result["data_time_range"] = {
                    "start": min_time.isoformat() if hasattr(min_time, 'isoformat') else str(min_time),
                    "end": max_time.isoformat() if hasattr(max_time, 'isoformat') else str(max_time)
                }

            # check data completeness
            metrics_count = {}
            for row in historical_data:
                metric = row.get('metric', '')
                if metric:
                    metrics_count[metric] = metrics_count.get(metric, 0) + 1

            predict_result["data_quality"] = {
                "total_records": len(historical_data),
                "metrics_available": list(metrics_count.keys()),
                "records_per_metric": metrics_count
            }

        # analyze time keywords in question
        time_keywords = {
            "today": 1,
            "tomorrow": 2,
            "next week": 7,
            "this month": 30
        }

        for keyword, days in time_keywords.items():
            if keyword in question:
                predict_result["prediction_hours"] = days * 24
                break

        # add room info
        if historical_data:
            room = historical_data[0].get('space_identifier', 'Unknown')
            predict_result["target_room"] = room

        # add aggregation info
        predict_result["aggregation_info"] = {
            "method": "hourly_aggregation",
            "description": "15-minute data aggregated to hourly averages",
            "benefit": "reduced data volume and improved performance"
        }

        return predict_result

    except Exception as e:
        logger.error(f"enhance prediction result failed: {str(e)}")

        return predict_result
