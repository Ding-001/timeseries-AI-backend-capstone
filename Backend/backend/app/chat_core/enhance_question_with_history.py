def enhance_question_with_history(current_question: str, history: list) -> str:
    """
    智能的问题增强：基于语义理解的上下文分析
    
    Args:
        current_question: 当前用户问题
        history: 对话历史列表
        
    Returns:
        增强后的问题字符串
    """
    if not history:
        return current_question
    
    # 快速检查：如果是独立的概念性问题，不需要上下文
    if _is_independent_question(current_question):
        return current_question
    
    # 使用智能上下文分析器
    from app.chat_core.context_analyzer import analyze_context_relevance, enhance_question_with_smart_context
    
    try:
        # 分析上下文相关性
        context_analysis = analyze_context_relevance(current_question, history)
        
        # 基于分析结果智能增强问题
        enhanced_question = enhance_question_with_smart_context(
            current_question, history, context_analysis
        )
        
        return enhanced_question
        
    except Exception as e:
        print(f"Smart context enhancement failed, using fallback: {e}")
        # 回退到简单的上下文增强
        return _fallback_enhance_question(current_question, history)


def _is_independent_question(question: str) -> bool:
    """
    判断问题是否是独立的概念性问题，不需要上下文
    """
    question_lower = question.lower()
    
    # 概念性问题关键词
    conceptual_indicators = [
        'how does', 'why does', 'what is', 'what are', 'what does',
        'how to', 'how can', 'explain', 'define', 'definition',
        'affect', 'impact', 'influence', 'cause', 'effect',
        'important', 'benefit', 'advantage', 'disadvantage',
        'generally', 'usually', 'typically', 'normally'
    ]
    
    # 如果包含概念性关键词，很可能是独立问题
    if any(indicator in question_lower for indicator in conceptual_indicators):
        return True
    
    # 检查是否包含具体的数据查询词汇
    data_indicators = [
        'room', 'space', 'building', 'level', 'floor',
        'value', 'measurement', 'data', 'result',
        'highest', 'lowest', 'average', 'maximum', 'minimum',
        'last week', 'yesterday', 'today', 'recent'
    ]
    
    # 如果包含数据查询词汇，可能需要上下文
    if any(indicator in question_lower for indicator in data_indicators):
        return False
    
    # 默认认为是独立问题
    return True


def _fallback_enhance_question(current_question: str, history: list) -> str:
    """
    回退机制：简单的上下文增强
    """
    if not history:
        return current_question
        
    # 简单检查是否可能需要上下文
    short_question = len(current_question.split()) <= 5
    has_pronouns = any(word in current_question.lower() for word in ["it", "this", "that", "the", "which", "what", "where"])
    recent_had_data = bool(history[-1].get("sql_result"))
    
    if short_question and has_pronouns and recent_had_data:
        recent_conv = history[-1]
        enhanced = f"""
Context: User previously asked "{recent_conv['question']}" and received data results.
Current question: "{current_question}"
This appears to be a follow-up question about the previous query results.
"""
        return enhanced
    
    return current_question


def _create_contextual_question(current_question: str, history: list) -> str:
    """
    智能地创建包含上下文的问题
    """
    # 提取最近对话中的关键信息
    context_info = _extract_context_info(history)
    
    # 根据当前问题类型和历史上下文，构建增强问题
    if any(word in current_question.lower() for word in ["room", "space", "location", "where", "which"]):
        # 如果询问位置信息，需要结合之前查询的条件和具体数据
        if context_info.get("related_data"):
            # 构建包含具体数据的上下文
            data_context = []
            for key, data in context_info["related_data"].items():
                data_context.append(f"Previous result: {data['metric']} = {data['value']} in {data['space']}")
            
            enhanced_question = f"{current_question}\n\nContext from previous query:\n"
            enhanced_question += "\n".join(data_context)
            enhanced_question += f"\nThe user is asking about the location related to the above data."
            return enhanced_question
        elif context_info.get("metric_conditions"):
            enhanced_question = f"Based on the previous query about {context_info['metric_conditions']}, {current_question}"
            enhanced_question += f"\n\nContext: The user previously asked about {context_info['previous_query_summary']}"
            return enhanced_question
    
    # 默认的上下文增强方式
    context_parts = ["Based on our previous conversation:"]
    
    for i, conv in enumerate(history, 1):
        context_parts.append(f"Q{i}: {conv['question']}")
        # 只包含简短的答案摘要，避免prompt过长
        answer_summary = conv['answer'][:200] + "..." if len(conv['answer']) > 200 else conv['answer']
        context_parts.append(f"A{i}: {answer_summary}")
        
        # 如果有SQL结果，也包含关键数据
        if "sql_result" in conv and conv["sql_result"]:
            context_parts.append(f"Data: {conv['sql_result'][:2]}")  # 只显示前2条数据
        context_parts.append("")
    
    context_parts.append(f"Current question: {current_question}")
    context_parts.append("\nPlease answer the current question considering the context from previous questions and answers.")
    
    return "\n".join(context_parts)


def _extract_context_info(history: list) -> dict:
    """
    从历史对话中提取关键上下文信息
    """
    context_info = {
        "metric_conditions": "",
        "previous_query_summary": "",
        "sql_results": [],
        "related_data": {}
    }
    
    if not history:
        return context_info
    
    # 分析最近的问题，提取关键信息
    recent_conv = history[-1]
    recent_question = recent_conv["question"].lower()
    
    # 提取SQL结果和相关数据
    if "sql_result" in recent_conv and recent_conv["sql_result"]:
        context_info["sql_results"] = recent_conv["sql_result"]
        
        # 分析SQL结果中的关键数据
        for row in recent_conv["sql_result"]:
            if isinstance(row, dict):
                if "metric" in row and "value" in row:
                    metric = row["metric"]
                    value = row["value"]
                    space = row.get("space", "unknown")
                    context_info["related_data"][f"{metric}_{space}"] = {
                        "metric": metric,
                        "value": value,
                        "space": space,
                        "timestamp": row.get("ts", "")
                    }
    
    # 检测指标和条件关键词
    metric_keywords = {
        "highest": "highest",
        "lowest": "lowest", 
        "maximum": "highest",
        "minimum": "lowest",
        "max": "highest",
        "min": "lowest",
        "average": "average",
        "mean": "average"
    }
    
    data_keywords = {
        "co2": "CO2",
        "temperature": "temperature", 
        "temp": "temperature",
        "humidity": "humidity",
        "occupancy": "occupancy"
    }
    
    # 提取条件和指标
    found_conditions = []
    found_metrics = []
    
    for keyword, condition in metric_keywords.items():
        if keyword in recent_question:
            found_conditions.append(condition)
    
    for keyword, metric in data_keywords.items():
        if keyword in recent_question:
            found_metrics.append(metric)
    
    if found_conditions and found_metrics:
        context_info["metric_conditions"] = f"{' '.join(found_conditions)} {' '.join(found_metrics)}"
        context_info["previous_query_summary"] = f"finding the {' '.join(found_conditions)} {' '.join(found_metrics)} value"
    
    return context_info