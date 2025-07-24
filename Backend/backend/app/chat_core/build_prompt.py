# 本文件对应需求：
# 5. prompt拼装给OpenAI llm
# - 原始问题+rag检索内容+sql结果（如有）

from typing import Optional

def build_prompt(question: str, rag_results: list, sql_result: Optional[list] = None, predict_result: Optional[dict] = None, data_context: str = "", has_chart: bool = False) -> str:
    """
    拼装prompt给OpenAI LLM
    
    Args:
        question: 用户原始问题
        rag_results: RAG检索结果（从Qdrant检索的相关文档片段）
        sql_result: SQL查询结果（可选，结构化数据）
        data_context: 其他数据上下文（可选）
        
    Returns:
        拼装好的prompt字符串
    """

    # 1. 构建基础prompt
    is_chat_only = sql_result is None and predict_result is None
    is_room_followup = sql_result and any(word in question.lower() for word in ["room", "name", "location", "space", "where"])
    
    # 统一的开头格式
    if is_chat_only:
        role_desc = "You are a helpful IAQ assistant for general questions and conversation."
    elif is_room_followup:
        role_desc = "You are providing room/location data. Use current results as primary source, reference previous context when relevant."
    else:
        role_desc = "You are an IAQ data analysis assistant."
    
    prompt_parts = [role_desc, "", f"User question: {question}", ""]
    # 2. 添加RAG检索结果
    if rag_results:
        title = "Background info:" if sql_result else "Relevant knowledge:"
        limit = 2 if sql_result else 3
        prefix = "Background: " if sql_result else ""
        
        prompt_parts.append(title)
        for i, result in enumerate(rag_results[:limit], 1):
            content = result.get('payload', {}).get('content', '')
            score = result.get('score', 0)
            prompt_parts.append(f"{i}. {prefix}{content} (relevance: {score:.3f})")
        prompt_parts.append("")
    
    # 3. 添加SQL查询结果（结构化数据）- 这是最权威的数据源
    if sql_result:
        prompt_parts.append("=== PRIMARY DATA SOURCE (Most Important) ===")
        prompt_parts.append("Current query results (ONLY use these fields):")
        
        # 分析查询结果包含的字段，明确数据范围
        available_fields = set()
        if sql_result and len(sql_result) > 0 and isinstance(sql_result[0], dict):
            available_fields = set(sql_result[0].keys())
            
        # 明确告知LLM哪些字段可用，并指导如何使用上下文
        if available_fields:
            prompt_parts.append(f"Available fields in current query: {', '.join(sorted(available_fields))}")
            prompt_parts.append("Data source guidance:")
            prompt_parts.append("- PRIMARY: Use current query data for direct answers")
            prompt_parts.append("- SECONDARY: Reference previous conversation context when relevant and accurate")
            prompt_parts.append("- PROHIBITED: Never invent or guess data not present in either source")
            prompt_parts.append("")
        
        # 格式化SQL结果数据
        def format_row(row):
            if not isinstance(row, dict):
                return str(row)
            parts = []
            if 'metric' in row and 'value' in row:
                parts.append(f"{row['metric']}: {row['value']}")
            if 'space' in row:
                parts.append(f"Room: {row['space']}")
            if 'ts' in row:
                parts.append(f"Time: {row['ts']}")
            return ' | '.join(parts) if parts else str(row)
        
        display_limit = 5
        for i, row in enumerate(sql_result[:display_limit], 1):
            prompt_parts.append(f"{i}. {format_row(row)}")
        
        if len(sql_result) > display_limit:
            prompt_parts.append(f"... and {len(sql_result) - display_limit} more rows")
        prompt_parts.append("")
    
    # 4. 添加预测结果
    if predict_result:
        if "error" in predict_result:
            prompt_parts.append(f"Prediction result: {predict_result['error']}")
        else:
            prompt_parts.append("Prediction result:")
            if "trend" in predict_result:
                # 趋势预测结果
                trend_info = predict_result
                prompt_parts.append(f"- Space: {trend_info.get('space', 'Unknown')}")
                prompt_parts.append(f"- Metric: {trend_info.get('metric', 'Unknown')}")
                prompt_parts.append(f"- Trend: {trend_info.get('trend', 'Unknown')}")
                prompt_parts.append(f"- Change percent: {trend_info.get('change_percent', 0)}%")
                prompt_parts.append(f"- Current value: {trend_info.get('current_value', 0)}")
                prompt_parts.append(f"- Predicted value: {trend_info.get('predicted_value', 0)}")
                prompt_parts.append(f"- Prediction duration: {trend_info.get('prediction_hours', 24)} hours")
            else:
                # 完整IAQ预测结果
                predictions = predict_result.get("predictions", {})
                for metric, data in predictions.items():
                    prompt_parts.append(f"- {metric} prediction:")
                    values = data.get("values", [])
                    if values:
                        prompt_parts.append(f"  Current value: {values[0]:.2f}")
                        prompt_parts.append(f"  Predicted value: {values[-1]:.2f}")
                        prompt_parts.append(f"  Change: {((values[-1] - values[0]) / values[0] * 100):.1f}%" if values[0] != 0 else "  Change: N/A")
        prompt_parts.append("")
    
    # 5. 添加其他数据上下文
    if data_context:
        prompt_parts.append(f"Other context: {data_context}")
        prompt_parts.append("")
    
    # 6. 添加回答要求（英文）
    if is_chat_only:
        # Chat类型的指令更简洁、更友好
        prompt_parts.extend([
            "Instructions:",
            "- Provide helpful, friendly responses",
            "- For IAQ-related questions, include relevant background information",
            "- For conversation summaries, organize information clearly",
            "- Keep responses concise and easy to understand",
            "- Answer in English"
        ])
    else:
        # 精简的分析指令
        instructions = [
            "INSTRUCTIONS:",
            "- Use current query data as primary source; reference previous context when relevant",
            "- Clearly distinguish current data from contextual information",
            "- Never invent data; only use current results or previous context"
        ]
        
        # 基于字段的分析策略
        if available_fields:
            has_measurements = 'value' in available_fields and 'metric' in available_fields
            has_location = 'space' in available_fields or any('room' in str(f).lower() for f in available_fields)
            
            if has_measurements:
                instructions.append("- Provide IAQ analysis: CO2 <400ppm (excellent), 400-1000ppm (good), 1000-5000ppm (acceptable), >5000ppm (poor)")
            elif has_location:
                instructions.append("- Focus on location data; reference measurement context when user asks for it")
        
        instructions.extend([
            "- Mark previous context as: 'Based on our previous discussion...'",
            "- Use English with proper units (ppm, °C, %)",
            "- CRITICAL: Never contradict current query data; clearly mark data sources!"
        ])
        
        prompt_parts.extend(instructions)
    # 新增：如果有图表，禁止说不会画图，只做分析
    if has_chart:
        prompt_parts.append(
            "NOTE: The user will see a chart generated below. Do NOT say you cannot draw graphs. Instead, provide a concise analysis or interpretation of the data shown in the chart. Do NOT suggest using Excel or Google Sheets."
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
        {"id": 1, "ts": "2024-01-01T10:00:00", "building": "Building1", "space": "A101", "level": "L1", "metric": "CO2", "value": 450.5, "kafka_offset": 100, "created_at": "2024-01-01T10:01:00"},
        {"id": 2, "ts": "2024-01-01T11:00:00", "building": "Building1", "space": "A101", "level": "L1", "metric": "CO2", "value": 460.2, "kafka_offset": 101, "created_at": "2024-01-01T11:01:00"}
    ]
    
    prompt = build_prompt(question, rag_results, sql_result)
    print("生成的prompt:")
    print("=" * 50)
    print(prompt)
    print("=" * 50)
