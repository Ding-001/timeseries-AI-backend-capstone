# build prompt for openai llm

from typing import Optional


def build_prompt(
    question: str,
    sql_result: Optional[list] = None,
    predict_result: Optional[dict] = None,
    data_context: str = "",
    has_chart: bool = False
) -> str:
    """
    build prompt for openai llm
    """
    # check if this is a chat only conversation
    is_chat_only = sql_result is None and predict_result is None

    # role description
    role_desc = "You are an IAQ assistant. Answer based on current data. When appropriate, refer to previous context or user history."

    prompt_parts = [role_desc, "", f"User question: {question}", ""]

    # extract available fields
    available_fields = set()
    if sql_result and len(sql_result) > 0 and isinstance(sql_result[0], dict):
        available_fields = set(sql_result[0].keys())

    # add sql result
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

    # add prediction result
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

    # add data context
    if data_context:
        prompt_parts.append(f"Other context: {data_context}")
        prompt_parts.append("")

    # add instructions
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

        # add iaq analysis suggestions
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

    # add chart reminder
    if has_chart:
        prompt_parts.append("")
        prompt_parts.append(
            "NOTE: The user will see a chart generated below. DO NOT say you cannot draw graphs. Just explain the chart logically. DO NOT mention Excel or Sheets."
        )

    return "\n".join(prompt_parts)
