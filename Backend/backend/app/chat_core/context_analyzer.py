# 通用的上下文分析器 - 基于语义理解而非关键词匹配

import os
from openai import OpenAI
from typing import Optional


def analyze_context_relevance(current_question: str, conversation_history: list, 
                            model: str = "gpt-3.5-turbo") -> dict:
    """
    通用的上下文相关性分析器
    
    Args:
        current_question: 当前问题
        conversation_history: 对话历史
        model: OpenAI模型
        
    Returns:
        dict: {
            "is_contextual": bool,  # 是否需要上下文
            "related_to_previous": bool,  # 是否与前一个问题相关
            "context_type": str,  # 上下文类型
            "suggested_intent": str  # 建议的意图分类
        }
    """
    if not conversation_history:
        return {
            "is_contextual": False,
            "related_to_previous": False,
            "context_type": "none",
            "suggested_intent": "unknown"
        }
    
    # 获取最近的对话
    recent_conv = conversation_history[-1]
    previous_question = recent_conv.get("question", "")
    previous_intent = recent_conv.get("intent", "")
    has_previous_data = bool(recent_conv.get("sql_result"))
    
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    prompt = f"""
Analyze contextual relationship between questions.

Previous: "{previous_question}" (intent: {previous_intent}, had_data: {has_previous_data})
Current: "{current_question}"

Return JSON:
- is_contextual: needs previous context?
- related_to_previous: asking about previous results?
- context_type: "follow_up", "clarification", "detail_request", or "independent"
- suggested_intent: "sql", "chat", or "predict"

Classification rules:
- If current is conceptual ("how does X affect Y", "what is X", "why X") → independent + chat
- If current asks for specific data ("room name", "which space", "value") → contextual + sql
- If current is completely new topic → independent + appropriate intent

JSON only: {{"is_contextual": bool, "related_to_previous": bool, "context_type": "string", "suggested_intent": "string"}}
"""

    try:
        response = openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
            temperature=0
        )
        
        import json
        result = json.loads(response.choices[0].message.content.strip())
        return result
        
    except Exception as e:
        print(f"Context analysis failed: {e}")
        # 回退机制：简单的启发式判断
        return _fallback_context_analysis(current_question, conversation_history)


def _fallback_context_analysis(current_question: str, conversation_history: list) -> dict:
    """
    回退机制：基于简单规则的上下文分析
    """
    if not conversation_history:
        return {"is_contextual": False, "related_to_previous": False, 
                "context_type": "independent", "suggested_intent": "chat"}
    
    recent_conv = conversation_history[-1]
    
    # 检查是否包含指代词或短问题
    contextual_indicators = ["it", "this", "that", "the", "which", "what", "where", "how", "tell me"]
    short_question = len(current_question.split()) <= 5
    has_indicators = any(word in current_question.lower() for word in contextual_indicators)
    previous_had_data = bool(recent_conv.get("sql_result"))
    
    is_contextual = (short_question and has_indicators and previous_had_data)
    
    return {
        "is_contextual": is_contextual,
        "related_to_previous": is_contextual,
        "context_type": "follow_up" if is_contextual else "independent", 
        "suggested_intent": "sql" if is_contextual else "chat"
    }


def enhance_question_with_smart_context(current_question: str, conversation_history: list,
                                      context_analysis: dict) -> str:
    """
    基于上下文分析结果智能增强问题
    """
    if not context_analysis["is_contextual"]:
        return current_question
    
    if not conversation_history:
        return current_question
        
    # 根据上下文类型决定如何增强问题
    context_type = context_analysis["context_type"]
    recent_conv = conversation_history[-1]
    
    if context_type == "follow_up" and recent_conv.get("sql_result"):
        # 这是对前次数据查询的追问
        enhanced = f"""
Based on the previous query: "{recent_conv['question']}"
Which returned data results, the user is now asking: "{current_question}"

Previous query context:
- Intent: {recent_conv.get('intent', 'unknown')}
- Had data results: Yes
- Data sample: {str(recent_conv['sql_result'][:2]) if recent_conv.get('sql_result') else 'None'}

Current question is asking for additional details about the previous query results.
"""
        return enhanced
        
    elif context_type == "detail_request":
        # 这是要求更多细节
        enhanced = f"""
Following up on the previous discussion about: "{recent_conv['question']}"
The user is now asking for more details: "{current_question}"

Please provide additional information related to the previous query.
"""
        return enhanced
        
    else:
        # 默认的上下文增强
        enhanced = f"""
Context: Previous question was "{recent_conv['question']}"
Current question: "{current_question}"
This appears to be related to the previous conversation.
"""
        return enhanced


# 示例用法
if __name__ == "__main__":
    # 测试用例
    history = [
        {
            "question": "What is the highest CO2 value?",
            "intent": "sql", 
            "sql_result": [{"metric": "CO2", "value": 431, "space": "K-C27-107"}]
        }
    ]
    
    test_questions = [
        "can you tell me the room name?",
        "what about the location?", 
        "tell me more details",
        "how about humidity levels?",
        "hello there"
    ]
    
    for q in test_questions:
        analysis = analyze_context_relevance(q, history)
        print(f"Q: {q}")
        print(f"Analysis: {analysis}")
        print("-" * 50)