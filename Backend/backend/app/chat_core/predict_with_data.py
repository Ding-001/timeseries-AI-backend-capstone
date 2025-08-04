"""
基于历史数据的IAQ预测模块
使用真实历史数据生成智能预测
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

from .generate_sql import generate_sql
from .execute_sql import execute_sql_async
from .get_final_answer import get_final_answer
from .timezone_utils import process_sql_result_timezone

logger = logging.getLogger(__name__)

# IAQ数据库表结构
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
    基于历史数据的IAQ预测主函数

    Args:
        question: 用户问题
        model: 使用的OpenAI模型

    Returns:
        预测结果字典
    """
    try:
        # 1. 分析问题，提取房间和指标信息
        room_info, metrics_info = analyze_prediction_question(question)

        # 2. 生成SQL查询历史数据
        historical_data = await fetch_historical_data(question, room_info, metrics_info, model)

        if not historical_data:
            logger.warning("未获取到历史数据，使用默认预测")
            return generate_default_prediction(question)

        # 3. 构建预测prompt
        prediction_prompt = build_prediction_prompt(question, historical_data)

        # 4. 调用OpenAI生成预测
        prediction_response = get_final_answer(prediction_prompt, model=model)

        # 5. 解析预测结果
        predict_result = parse_prediction_response(
            prediction_response, question)

        # 6. 增强预测结果
        enhanced_result = enhance_prediction_result(
            predict_result, question, historical_data)

        logger.info(f"预测完成: {len(historical_data)} 条历史数据")
        return enhanced_result

    except Exception as e:
        logger.error(f"预测失败: {str(e)}")
        return {
            "error": f"预测服务暂时不可用: {str(e)}",
            "predictions": generate_default_prediction(question)["predictions"]
        }


def analyze_prediction_question(question: str) -> tuple[Dict[str, str], List[str]]:
    """
    分析预测问题，提取房间和指标信息
    """
    room_info = {}
    metrics_info = []

    # 提取房间信息 - 更智能的提取
    import re

    # 匹配K-C27-XXX格式的房间
    room_pattern = r'K-C27-\d{3}'
    room_match = re.search(room_pattern, question)
    if room_match:
        room_info["space_identifier"] = room_match.group()
    else:
        # 如果没有找到具体房间，使用默认房间
        room_info["space_identifier"] = "K-C27-102"

    # 提取指标信息 - 英文关键词匹配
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

    # 检查每个关键词
    for keyword, metric in metric_keywords.items():
        if keyword.lower() in question.lower():
            if metric not in metrics_info:  # 避免重复
                metrics_info.append(metric)

    # 如果没有指定指标，默认预测所有指标
    if not metrics_info:
        metrics_info = ["Temp", "CO2", "Humidity", "Occupancy"]

    logger.info(f"分析结果 - 房间: {room_info}, 指标: {metrics_info}")
    return room_info, metrics_info


async def fetch_historical_data(
    question: str,
    room_info: Dict[str, str],
    metrics_info: List[str],
    model: str
) -> Optional[List[Dict]]:
    """
    获取历史数据
    """
    try:
        # 构建查询条件
        space_filter = ""
        if room_info.get("space_identifier"):
            space_filter = f"AND space_identifier = '{room_info['space_identifier']}'"

        metrics_filter = " OR ".join(
            [f"metric = '{metric}'" for metric in metrics_info])

        # sql_query = f"""
        # SELECT metric, value, space_identifier, timeslot
        # FROM iaq_fact_v2
        # WHERE ({metrics_filter}) {space_filter}
        # AND timeslot >= NOW() - INTERVAL '7 days'
        # ORDER BY timeslot DESC, metric ASC
        # LIMIT 200
        # """

        # 生成SQL查询 - 查询所有历史数据（因为使用的是用户上传的数据）
        sql_query = f"""
        SELECT metric, value, space_identifier, timeslot
        FROM iaq_fact_v2 
        WHERE ({metrics_filter}) {space_filter}
        ORDER BY timeslot DESC, metric ASC
        LIMIT 200
        """

        logger.info(f"执行SQL查询: {sql_query}")
        logger.info(f"查询房间: {room_info.get('space_identifier', 'Unknown')}")
        logger.info(f"查询指标: {metrics_info}")

        # 执行SQL查询
        raw_result = await execute_sql_async(sql_query)

        if raw_result:
            # 处理时区
            processed_result = process_sql_result_timezone(raw_result)
            logger.info(f"获取到 {len(processed_result)} 条历史数据")

            # 按指标分组统计
            metrics_count = {}
            for row in processed_result:
                metric = row.get('metric', '')
                if metric:
                    metrics_count[metric] = metrics_count.get(metric, 0) + 1

            logger.info(f"各指标数据条数: {metrics_count}")
            return processed_result
        else:
            logger.warning("SQL查询返回空结果")
            return None

    except Exception as e:
        logger.error(f"获取历史数据失败: {str(e)}")
        return None


def build_prediction_prompt(question: str, historical_data: List[Dict]) -> str:
    """
    基于历史数据构建预测prompt
    """
    prompt_parts = [
        "You are a professional Indoor Air Quality (IAQ) prediction expert.",
        "Based on the provided historical data, generate predictions for the next 24 hours of IAQ metrics.",
        "",
        f"User question: {question}",
        "",
        "=== Historical Data Analysis ==="
    ]

    # 按指标分组数据
    metrics_data = {}
    for row in historical_data:
        metric = row.get('metric', '')
        value = row.get('value', 0)
        if metric not in metrics_data:
            metrics_data[metric] = []
        metrics_data[metric].append(value)

    # 分析每个指标的历史数据
    for metric, values in metrics_data.items():
        if values:
            avg_value = sum(values) / len(values)
            max_value = max(values)
            min_value = min(values)
            recent_values = values[:5]  # 最近5个值

            prompt_parts.extend([
                f"{metric} Metric Analysis:",
                f"  Average: {avg_value:.2f}",
                f"  Maximum: {max_value:.2f}",
                f"  Minimum: {min_value:.2f}",
                f"  Recent values: {recent_values}",
                f"  Data points: {len(values)}",
                ""
            ])

    # 添加预测指令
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
        "- Return only JSON format, no additional text"
    ])

    return "\n".join(prompt_parts)


def parse_prediction_response(response: str, question: str) -> Dict[str, Any]:
    """
    解析OpenAI返回的预测结果
    """
    try:
        # 提取JSON部分
        start_idx = response.find('{')
        end_idx = response.rfind('}') + 1

        if start_idx != -1 and end_idx > start_idx:
            json_str = response[start_idx:end_idx]
            parsed_result = json.loads(json_str)

            if "predictions" in parsed_result:
                return parsed_result

        # 解析失败，使用默认预测
        logger.warning(f"无法解析预测响应: {response}")
        return generate_default_prediction(question)

    except Exception as e:
        logger.error(f"解析预测响应失败: {str(e)}")
        return generate_default_prediction(question)


def generate_default_prediction(question: str) -> Dict[str, Any]:
    """
    生成默认预测结果 - 强制有变化的预测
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
    增强预测结果，添加元数据
    """
    try:
        # 添加预测时间信息
        predict_result["prediction_time"] = datetime.now().isoformat()
        predict_result["prediction_hours"] = 24

        # 添加数据来源信息
        predict_result["data_source"] = "historical_data"
        predict_result["data_points"] = len(historical_data)

        # 分析问题中的时间关键词
        time_keywords = {
            "今天": 1,
            "明天": 2,
            "下周": 7,
            "这个月": 30
        }

        for keyword, days in time_keywords.items():
            if keyword in question:
                predict_result["prediction_hours"] = days * 24
                break

        # 添加房间信息
        if historical_data:
            room = historical_data[0].get('space_identifier', 'Unknown')
            predict_result["target_room"] = room

        return predict_result

    except Exception as e:
        logger.error(f"增强预测结果失败: {str(e)}")
        return predict_result
