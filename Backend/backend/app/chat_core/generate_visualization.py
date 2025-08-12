import os
from openai import OpenAI
import logging
from typing import List, Dict, Any, Optional
import json

logger = logging.getLogger(__name__)


def generate_visualization(
    data: List[Dict[str, Any]],
    user_instruction: str = "Generate an ECharts option JSON for a simple bar chart based on the data.",
    model: str = "gpt-4o"
) -> Optional[dict]:
    """
    generate visualization option with openai llm
    Args:
        data: structured data (list of dicts)
        user_instruction: user optional visualization requirement
        model: OpenAI model name
    Returns:
        ECharts option object, return None if parsing fails
    """
    try:
        openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        prompt = f"""
You are a data visualization expert. Based on the following structured data and user requirement, choose the most appropriate chart type (bar, line, pie, scatter, etc.) and generate a valid ECharts option JSON for the chart.

PERFORMANCE GUIDELINES:
- Data has been pre-aggregated to hourly intervals for optimal performance
- For time-series data, use line charts with proper time formatting
- Limit data points to maximum 200 for smooth rendering
- Use appropriate chart types: line for trends, bar for comparisons, pie for proportions

CHART REQUIREMENTS:
- The option must include: title, tooltip, legend, xAxis/yAxis (if applicable), and series with proper .name field.
- If the user requests a specific chart type, follow the instruction.
- If not, analyze the data and select the best chart type for clear and effective visualization.
- Only output the JSON object, do not include any explanation or code block markers.
- The JSON must be directly usable by echarts.setOption(option).
- Use English for all labels and titles.
- Do NOT use any JavaScript functions or code in the JSON (e.g., no 'function (value) {{...}}'), only use standard JSON values.
- If you cannot generate a chart, return an empty JSON object: {{}}, do not output any natural language explanation.

[User Requirement]
{user_instruction}

[Data]
{data}
"""
        response = openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000,
            temperature=0
        )
        # extract JSON
        content = response.choices[0].message.content.strip()
        # remove code block marker (if any)
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        content = content.strip('`\n ')
        try:
            option = json.loads(content)
            # check if option contains required fields
            required_keys = ["title", "tooltip", "legend", "series"]
            if all(k in option for k in required_keys):
                logger.info("ECharts option generated successfully.")

                return option
            else:
                logger.warning(
                    f"ECharts option missing required fields: {option.keys()}")

                return None
        except Exception as e:
            logger.error(f"Failed to parse JSON: {e}\nContent: {content}")

            return None
    except Exception as e:
        logger.error(f"Failed to generate chart option with GPT-4o: {e}")

        return None
