def generate_conversation_summary(history: list) -> str:
    """generate conversation summary"""
    if not history:
        return "No previous conversation history."

    # get recent 5 conversations
    recent_history = history[-5:] if len(history) > 5 else history
    summary_parts = ["Previous conversation summary:"]
    for i, conv in enumerate(recent_history, 1):
        question = conv.get("question", "")
        answer = conv.get("answer", "")[
            :150] + "..." if len(conv.get("answer", "")) > 150 else conv.get("answer", "")
        timestamp = conv.get("timestamp", "")
        summary_parts.append(f"{i}. Q: {question}")
        summary_parts.append(f"   A: {answer}")
        if conv.get("sql_result"):
            summary_parts.append(
                f"   Data: {len(conv['sql_result'])} records found")
        summary_parts.append("")

    return "\n".join(summary_parts)
