# 本文件对应需求：
# 5. prompt拼装给OpenAI llm
# - 原始问题+rag检索内容+sql结果（如有）

from typing import Optional

def build_prompt(question: str, rag_results: list, sql_result: Optional[list] = None, predict_result: Optional[dict] = None, data_context: str = "") -> str:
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
    prompt_parts = [
        "You are an intelligent assistant, mainly focused on IAQ (Indoor Air Quality) data analysis, but you can also engage in general conversation. Please answer the user's question based on the following information:",
        "",
        f"User question: {question}",
        ""
    ]
    # 2. 添加RAG检索结果（背景知识）
    if rag_results:
        prompt_parts.append("Relevant background knowledge:")
        for i, result in enumerate(rag_results[:3], 1):  # 只取前3个最相关的结果
            payload = result.get('payload', {})
            content = payload.get('content', '')
            score = result.get('score', 0)
            prompt_parts.append(f"{i}. {content} (relevance: {score:.3f})")
        prompt_parts.append("")
    
    # 3. 添加SQL查询结果（结构化数据）
    if sql_result:
        prompt_parts.append("Queried data:")
        if len(sql_result) <= 5:  # 如果数据不多，全部显示
            for row in sql_result:
                prompt_parts.append(f"- {row}")
        else:  # 数据太多，只显示前5条和统计信息
            for row in sql_result[:5]:
                prompt_parts.append(f"- {row}")
            prompt_parts.append(f"- ... {len(sql_result) - 5} more rows")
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
    prompt_parts.extend([
        "Please answer the user's question in English based on the above information. Requirements:",
        "1. The answer should be accurate and professional.",
        "2. If there is data, please cite specific values.",
        "3. If there is background knowledge, please combine and explain it.",
        "4. If the information is insufficient, please state what more is needed.",
        "5. The answer should be concise and clear."
    ])
    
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
        {"ts": "2024-01-01T10:00:00", "space": "A101", "metric": "CO2", "value": 450.5},
        {"ts": "2024-01-01T11:00:00", "space": "A101", "metric": "CO2", "value": 460.2}
    ]
    
    prompt = build_prompt(question, rag_results, sql_result)
    print("生成的prompt:")
    print("=" * 50)
    print(prompt)
    print("=" * 50)
