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
        "你是一个智能助手，主要专注于IAQ（室内空气质量）数据分析，但也可以进行一般性对话。请根据以下信息回答用户问题：",
        "",
        f"用户问题：{question}",
        ""
    ]

    # 2. 添加RAG检索结果（背景知识）
    if rag_results:
        prompt_parts.append("相关背景知识：")
        for i, result in enumerate(rag_results[:3], 1):  # 只取前3个最相关的结果
            payload = result.get('payload', {})
            content = payload.get('content', '')
            score = result.get('score', 0)
            prompt_parts.append(f"{i}. {content} (相关度: {score:.3f})")
        prompt_parts.append("")
    
    # 3. 添加SQL查询结果（结构化数据）
    if sql_result:
        prompt_parts.append("查询到的数据：")
        if len(sql_result) <= 5:  # 如果数据不多，全部显示
            for row in sql_result:
                prompt_parts.append(f"- {row}")
        else:  # 数据太多，只显示前5条和统计信息
            for row in sql_result[:5]:
                prompt_parts.append(f"- {row}")
            prompt_parts.append(f"- ... 还有 {len(sql_result) - 5} 条数据")
        prompt_parts.append("")
    
    # 4. 添加预测结果
    if predict_result:
        if "error" in predict_result:
            prompt_parts.append(f"预测结果：{predict_result['error']}")
        else:
            prompt_parts.append("预测结果：")
            if "trend" in predict_result:
                # 趋势预测结果
                trend_info = predict_result
                prompt_parts.append(f"- 空间：{trend_info.get('space', '未知')}")
                prompt_parts.append(f"- 指标：{trend_info.get('metric', '未知')}")
                prompt_parts.append(f"- 趋势：{trend_info.get('trend', '未知')}")
                prompt_parts.append(f"- 变化幅度：{trend_info.get('change_percent', 0)}%")
                prompt_parts.append(f"- 当前值：{trend_info.get('current_value', 0)}")
                prompt_parts.append(f"- 预测值：{trend_info.get('predicted_value', 0)}")
                prompt_parts.append(f"- 预测时长：{trend_info.get('prediction_hours', 24)}小时")
            else:
                # 完整IAQ预测结果
                predictions = predict_result.get("predictions", {})
                for metric, data in predictions.items():
                    prompt_parts.append(f"- {metric}预测：")
                    values = data.get("values", [])
                    if values:
                        prompt_parts.append(f"  当前值：{values[0]:.2f}")
                        prompt_parts.append(f"  预测值：{values[-1]:.2f}")
                        prompt_parts.append(f"  变化：{((values[-1] - values[0]) / values[0] * 100):.1f}%" if values[0] != 0 else "  变化：无法计算")
        prompt_parts.append("")
    
    # 5. 添加其他数据上下文
    if data_context:
        prompt_parts.append(f"其他上下文：{data_context}")
        prompt_parts.append("")
    
    # 6. 添加回答要求
    prompt_parts.extend([
        "请根据以上信息，用中文回答用户问题。要求：",
        "1. 回答要准确、专业",
        "2. 如果有数据，请引用具体数值",
        "3. 如果有背景知识，请结合说明",
        "4. 如果信息不足，请说明需要更多信息",
        "5. 回答要简洁明了"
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
