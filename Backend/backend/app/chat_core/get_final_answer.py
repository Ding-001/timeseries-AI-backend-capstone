# 本文件对应需求：
# 6. 调用chat completion接口生成自然语言回答
# - 用OpenAI LLM生成最终回答

import logging
from app.chat_core.openai_client import openai_client

logger = logging.getLogger(__name__)

def get_final_answer(prompt: str, model: str = "gpt-4o") -> str:
    """
    用OpenAI LLM生成最终自然语言回答
    Args:
        prompt: 拼装好的prompt
        model: 使用的OpenAI模型名
    Returns:
        生成的回答字符串
    """
    try:
        response = openai_client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
<<<<<<<< HEAD:Backend/backend/app/chat_core/get_final_answer.py
                    "content": "IAQ specialist. Provide data-driven analysis citing specific values. Concise, professional, English only."
========
                    "content": "You are an IAQ (Indoor Air Quality) specialist. Provide accurate, data-driven analysis. When data is available, cite specific values. Be concise and professional. Always respond in English."
>>>>>>>> origin/main:Backend/backend/app/vectorstore/get_final_answer.py
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=1000,
            temperature=0.3,  # 较低的温度，保证回答的准确性
            timeout=30
        )
        answer = response.choices[0].message.content.strip()
        logger.info(f"OpenAI API调用成功，生成长度: {len(answer)}")
        return answer
    except Exception as e:
        logger.error(f"OpenAI API调用失败: {str(e)}")
        return f"抱歉，生成回答时出现错误: {str(e)}"


# 示例用法
if __name__ == "__main__":
    # 测试用的prompt
    test_prompt = """
你是一个专业的IAQ（室内空气质量）数据分析助手。请根据以下信息回答用户问题：

用户问题：A101房间的CO2浓度怎么样？

相关背景知识：
1. CO2浓度是室内空气质量的重要指标，正常范围应该在400-1000ppm之间。 (相关度: 0.950)
2. A101房间位于建筑东侧，通风条件良好。 (相关度: 0.870)

查询到的数据：
- {'ts': '2024-01-01T10:00:00', 'space': 'A101', 'metric': 'CO2', 'value': 450.5}
- {'ts': '2024-01-01T11:00:00', 'space': 'A101', 'metric': 'CO2', 'value': 460.2}

请根据以上信息，用中文回答用户问题。要求：
1. 回答要准确、专业
2. 如果有数据，请引用具体数值
3. 如果有背景知识，请结合说明
4. 如果信息不足，请说明需要更多信息
5. 回答要简洁明了
"""

    # 需要设置OPENAI_API_KEY环境变量
    if not os.getenv("OPENAI_API_KEY"):
        print("请设置OPENAI_API_KEY环境变量")
        print("示例: export OPENAI_API_KEY='your-api-key'")
    else:
        answer = get_final_answer(test_prompt)
        print("生成的回答:")
        print("=" * 50)
        print(answer)
        print("=" * 50)
