import os
import json
import logging
from typing import List, Dict
from openai import OpenAI

# configure logger
logger = logging.getLogger(__name__)

# configuration
API_KEY = os.getenv("OPENAI_API_KEY")
MODEL_NAME = "gpt-3.5-turbo"   # default model to use for completions
AVAILABLE_MODELS = [
    "gpt-3.5-turbo",
    "gpt-4",
    "gpt-4-turbo",
    "gpt-4o",
    "gpt-4o-mini"
]  # available models for selection
PERSONA = (                # system prompt / persona
    "You are an intelligent analyst with 10 years of building environmental engineering experience "
    "and a strong data-science background. Using the user's C27 building IAQ time-series data, you will:\n"
    "1. Analyze trends, seasonality, and anomalies\n"
    "2. Generate a 7-day forecast using ARIMA or Prophet, including 90% confidence intervals\n"
    "3. Summarize your key findings in plain language and provide two actionable recommendations\n\n"
    "In your response, first list **Key Takeaways**, then present a **Detailed Analysis** section, "
    "and finish with **Recommendations**."
)
LOG_FILENAME = "./user_messages.json"  # path to chat history file

# helper functions


def load_history(file_name: str) -> List[Dict]:
    """
    Load prior user/assistant messages from JSON file.
    Returns empty list if file is missing or unreadable.
    """
    if not os.path.exists(file_name):
        return []
    try:
        with open(file_name, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Could not load history: {e}")
        return []


def save_history(file_name: str, history: List[Dict]):
    """
    Save only user and assistant messages to JSON file.
    """
    try:
        with open(file_name, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"Could not save history: {e}")


def get_answer(question: str, data: str = "", model: str | None = None) -> str:
    """
    Send the question plus optional data summary, persona, and loaded history to the OpenAI model.
    Logs and returns the assistant's reply.

    Args:
        question: The user's question
        data: Optional data context
        model: The model to use (defaults to MODEL_NAME if not provided)
    """
    # use default model if none specified or if specified model is not available
    selected_model = model if model and model in AVAILABLE_MODELS else MODEL_NAME

    # 1. build initial messages list with persona
    messages: List[Dict] = [{"role": "system", "content": PERSONA}]
    # 2. load and append conversation history
    history = load_history(LOG_FILENAME)
    if history:
        messages.extend(history)
        logger.info(f"Loaded {len(history)} prior messages.")
    # 3. build user message content combining data snippet and question
    content = f"{data}\n\n{question}" if data else question
    user_msg = {"role": "user", "content": content}
    messages.append(user_msg)
    # 4. call OpenAI API with selected model
    client = OpenAI(api_key=API_KEY)
    resp = client.chat.completions.create(
        model=selected_model,
        messages=messages
    )
    answer = resp.choices[0].message.content.strip()
    # 5. display and record
    logger.info(f"Assistant response (using {selected_model}): {answer}")
    history.append(user_msg)
    history.append({"role": "assistant", "content": answer})
    save_history(LOG_FILENAME, history)
    return answer


# main loop
if __name__ == "__main__":
    # basic sanity check
    if not API_KEY or not API_KEY.startswith("sk-"):
        logger.error("API_KEY is not set correctly.")
        exit(1)

    while True:
        # 1) read the user's question
        q = input("Input your question:\n")
        if q.lower() in ("exit", "quit"):
            logger.info("Goodbye!")
            break
        # 2) read optional data snippet; leave empty to skip
        d = input("Input optional data snippet (press Enter to skip):\n")
        # 3) get and print the answer
        get_answer(q, d)
