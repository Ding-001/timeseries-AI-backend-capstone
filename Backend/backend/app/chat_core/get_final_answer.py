# generate final answer with openai llm

import logging
from app.chat_core.openai_client import openai_client

logger = logging.getLogger(__name__)


def get_final_answer(prompt: str, model: str = "gpt-4o") -> str:
    """
    generate final answer with openai llm
    Args:
        prompt: assembled prompt
        model: OpenAI model name
    Returns:
        generated answer string
    """
    try:
        response = openai_client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "IAQ specialist. Provide data-driven analysis citing specific values. Concise, professional, English only."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=1000,
            temperature=0.3,  # ensure answer accuracy
            timeout=30
        )
        answer = response.choices[0].message.content.strip()
        logger.info(
            f"OpenAI API call successful, generated length: {len(answer)}")

        return answer
    except Exception as e:
        logger.error(f"OpenAI API call failed: {str(e)}")

        return f"Sorry, error occurred when generating answer: {str(e)}"
