import os
from app.chat_core.openai_client import openai_client
from app.chat_core.qa_storage import retrieve_similar_qa
from app import crud


def enhance_question_with_history(current_question: str, user_id: str, db_session, n_recent: int = 3, k_qdrant: int = 3, model: str = "gpt-4o") -> str:
    """
    enhance current question with recent N short_answer and Qdrant top-k related Q&A
    """
    if is_independent_question(current_question, model=model):
        return current_question

    # get recent N short_answer from database
    recent_history = crud.get_chat_history_by_user(
        session=db_session, user_id=user_id, skip=0, limit=n_recent)
    recent_context = "\n".join([
        f"Q: {h.question}\nA: {h.short_answer or h.answer}" for h in recent_history if h.short_answer or h.answer
    ])

    # qdrant retrieve top-k related Q&A
    similar_qa = retrieve_similar_qa(current_question, top_k=k_qdrant)
    qdrant_context = "\n".join([
        f"Q: {qa['question']}\nA: {qa['answer']}" for qa in similar_qa
    ])

    # build prompt to openai llm
    context = ""
    if recent_context:
        context += f"Recent conversation:\n{recent_context}\n\n"
    if qdrant_context:
        context += f"Relevant previous Q&A from knowledge base:\n{qdrant_context}\n\n"

    recent_part = f"Recent conversation:\n{recent_context}\n" if recent_context else ""
    qdrant_part = f"Relevant previous Q&A from knowledge base:\n{qdrant_context}\n" if qdrant_context else ""

    prompt = f"""
You are an assistant that helps clarify user questions using prior conversation history and relevant Q&A. Your goal is to rewrite the current question into a fully self-contained one **only if** necessary.

Instructions:
1. If the current question is already clear and self-contained, return it as is.
2. If the current question depends on prior information (e.g., "that value", "those rooms"), rewrite it to include the necessary context.
3. Only return the final version of the question. Do not add explanations.

{recent_part}{qdrant_part}Current question: "{current_question}"
"""

    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=128,
        temperature=0
    )
    return response.choices[0].message.content.strip()


def is_independent_question(question: str, model: str = "gpt-4o") -> bool:
    """
    use llm to determine if the question is independent
    return True if the question is independent, False if it needs context
    """
    prompt = f"""
You are a binary classifier. Determine whether the following question can be fully understood and answered without referring to any prior conversation.

Respond with only "YES" or "NO".

Question:
"{question}"
"""
    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=3,
        temperature=0
    )
    answer = response.choices[0].message.content.strip().upper()
    return answer == "YES"
