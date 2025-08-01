# 本文件对应需求：
# 5. prompt拼装给OpenAI llm
# - 原始问题+rag检索内容+sql结果（如有）

from typing import Optional


def build_prompt(
    question: str,
    sql_result: Optional[list] = None,
    predict_result: Optional[dict] = None,
    data_context: str = "",
    has_chart: bool = False
) -> str:
    """
    构建用于 OpenAI LLM 的 prompt 内容
    """
    # 判定是否是chat类对话
    is_chat_only = sql_result is None and predict_result is None

    # 角色设定（统一版本）
    role_desc = "You are an IAQ assistant. Answer based on current data. When appropriate, refer to previous context or user history."

    prompt_parts = [role_desc, "", f"User question: {question}", ""]

    # 提前提取可用字段（用于分析提示）
    available_fields = set()
    if sql_result and len(sql_result) > 0 and isinstance(sql_result[0], dict):
        available_fields = set(sql_result[0].keys())

    # 1. 添加 SQL 查询结果
    if sql_result:
        prompt_parts.append("=== PRIMARY DATA SOURCE (Most Important) ===")
        prompt_parts.append("Current query results (ONLY use these fields):")
        if available_fields:
            prompt_parts.append(
                f"Available fields: {', '.join(sorted(available_fields))}")
            prompt_parts.extend([
                "Data source guidance:",
                "- PRIMARY: Use current query data for direct answers",
                "- SECONDARY: Reference previous context when relevant",
                "- PROHIBITED: Never guess data not in source",
                ""
            ])

        def format_row(row):
            if not isinstance(row, dict):
                return str(row)
            parts = []
            if 'metric' in row and 'value' in row:
                parts.append(f"{row['metric']}: {row['value']}")
            if 'space_identifier' in row:
                parts.append(f"Room: {row['space_identifier']}")
            if 'timeslot' in row:
                parts.append(f"Time: {row['timeslot']}")
            return ' | '.join(parts) if parts else str(row)

        display_limit = 5
        for i, row in enumerate(sql_result[:display_limit], 1):
            prompt_parts.append(f"{i}. {format_row(row)}")
        if len(sql_result) > display_limit:
            prompt_parts.append(
                f"... and {len(sql_result) - display_limit} more rows")
        prompt_parts.append("")

    # 2. 添加预测结果（如果有）
    if predict_result:
        prompt_parts.append("Prediction result:")
        if "error" in predict_result:
            prompt_parts.append(f"- Error: {predict_result['error']}")
        elif "trend" in predict_result:
            trend_info = predict_result
            prompt_parts.extend([
                f"- Space: {trend_info.get('space', 'Unknown')}",
                f"- Metric: {trend_info.get('metric', 'Unknown')}",
                f"- Trend: {trend_info.get('trend', 'Unknown')}",
                f"- Change percent: {trend_info.get('change_percent', 0)}%",
                f"- Current value: {trend_info.get('current_value', 0)}",
                f"- Predicted value: {trend_info.get('predicted_value', 0)}",
                f"- Prediction duration: {trend_info.get('prediction_hours', 24)} hours",
                ""
            ])
        else:
            predictions = predict_result.get("predictions", {})
            for metric, data in predictions.items():
                values = data.get("values", [])
                if values:
                    prompt_parts.extend([
                        f"- {metric} prediction:",
                        f"  Current value: {values[0]:.2f}",
                        f"  Predicted value: {values[-1]:.2f}",
                        f"  Change: {((values[-1] - values[0]) / values[0] * 100):.1f}%" if values[0] != 0 else "  Change: N/A"
                    ])
            prompt_parts.append("")

    # 3. 添加上下文数据
    if data_context:
        prompt_parts.append(f"Other context: {data_context}")
        prompt_parts.append("")

    # 4. 添加指令（Instructions）
    instructions = []

    if is_chat_only:
        instructions += [
            "INSTRUCTIONS:",
            "- Provide helpful, friendly responses",
            "- For IAQ-related questions, include relevant background info",
            "- For conversation summaries, organize clearly",
            "- Keep responses concise and easy to understand",
            "- Answer in English",
            "",
            "After your response, briefly suggest what the user can ask next (e.g., room data, trends, predictions, charts, analysis)."
        ]
    else:
        instructions += [
            "INSTRUCTIONS:",
            "- Use current query data as primary source",
            "- Reference previous context only when relevant",
            "- Never invent data; only use real data",
            "- Use English with proper units (ppm, °C, %)"
        ]

        # 加入基于字段的 IAQ 分析建议
        if 'value' in available_fields and 'metric' in available_fields:
            instructions.append(
                "- IAQ guidance: CO2 <400ppm (excellent), 400-1000ppm (good), >1000ppm (poor)"
            )
        if 'space_identifier' in available_fields:
            instructions.append(
                "- When user asks about location, clarify with room info and related metrics"
            )

        instructions.append(
            "- Mark context like: 'Based on our previous discussion...'")
        instructions.append(
            "- CRITICAL: Never contradict current data; always cite source")

    prompt_parts.append("")
    prompt_parts.extend(instructions)

    # 5. 图表提醒（如果有图）
    if has_chart:
        prompt_parts.append("")
        prompt_parts.append(
            "NOTE: The user will see a chart generated below. DO NOT say you cannot draw graphs. Just explain the chart logically. DO NOT mention Excel or Sheets."
        )

    return "\n".join(prompt_parts)


# 示例用法
if __name__ == "__main__":
    # 测试prompt拼装
    question = "A101房间的CO2浓度怎么样？"

    # 模拟RAG结果
    rag_results = [
        {
            "score": 0.95,
            "payload": {
                "content": "CO2浓度是室内空气质量的重要指标，正常范围应该在400-1000ppm之间。"
            }
        },
        {
            "score": 0.87,
            "payload": {
                "content": "A101房间位于建筑东侧，通风条件良好。"
            }
        }
    ]

    # 模拟SQL结果
    sql_result = [
        {"id": 1, "ts": "2024-01-01T10:00:00", "building": "Building1", "space": "A101", "level": "L1",
            "metric": "CO2", "value": 450.5, "kafka_offset": 100, "created_at": "2024-01-01T10:01:00"},
        {"id": 2, "ts": "2024-01-01T11:00:00", "building": "Building1", "space": "A101", "level": "L1",
            "metric": "CO2", "value": 460.2, "kafka_offset": 101, "created_at": "2024-01-01T11:01:00"}
    ]

    prompt = build_prompt(question, rag_results, sql_result)
    print("生成的prompt:")
    print("=" * 50)
    print(prompt)
    print("=" * 50)
