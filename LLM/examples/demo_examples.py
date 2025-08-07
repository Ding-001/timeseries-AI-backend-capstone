#!/usr/bin/env python3
"""
IAQ LLM 演示最佳问答例子
针对训练数据中的具体问题进行测试，展示模型的最强能力
"""

from openai import OpenAI
import time

# 连接到本地API
client = OpenAI(
    api_key="test",
    base_url="https://else-ricky-image-plain.trycloudflare.com/v1"
)

def ask_question(question, expected_keywords=None):
    """测试单个问题并分析回答质量"""
    print(f"\n🔹 问题: {question}")
    
    start_time = time.time()
    try:
        response = client.chat.completions.create(
            model="iaq-model",
            messages=[{"role": "user", "content": question}],
            max_tokens=150,
            temperature=0.1
        )
        
        answer = response.choices[0].message.content.strip()
        response_time = time.time() - start_time
        
        print(f"📝 回答: {answer}")
        print(f"⏱️  响应时间: {response_time:.2f}s")
        
        # 关键词匹配评估
        if expected_keywords:
            found_keywords = []
            for keyword in expected_keywords:
                if keyword.lower() in answer.lower():
                    found_keywords.append(keyword)
            
            print(f"🎯 匹配关键词: {found_keywords} / {expected_keywords}")
            print(f"✅ 匹配度: {len(found_keywords)}/{len(expected_keywords)}")
        
        return answer, response_time
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        return None, 0

def main():
    print("🚀 IAQ LLM 最佳演示问答测试")
    print("=" * 60)
    
    # 分类展示不同类型的最佳问题
    
    print("\n🎯 类别1: 专业知识问答（效果最佳）")
    print("-" * 40)
    
    ask_question(
        "What affects indoor air quality?", 
        ["CO2", "Temperature", "Humidity", "Occupancy"]
    )
    
    ask_question(
        "Why is ventilation important for IAQ?",
        ["CO2", "air", "ventilation"]
    )
    
    print("\n🏢 类别2: 房间数据查询（训练数据支持）")
    print("-" * 40)
    
    ask_question(
        "What is the CO2 in room K-C27-106?",
        ["CO2", "K-C27-106"]
    )
    
    ask_question(
        "How is the temperature in room K-C27-108?",
        ["temperature", "K-C27-108"]
    )
    
    ask_question(
        "What is the humidity level in room K-C27-109?",
        ["humidity", "K-C27-109"]
    )
    
    print("\n📊 类别3: 房间比较分析")
    print("-" * 40)
    
    ask_question(
        "Compare CO2 between K-C27-106 and K-C27-107",
        ["K-C27-106", "K-C27-107", "CO2"]
    )
    
    ask_question(
        "Which room has better air quality?",
        ["room", "air quality"]
    )
    
    print("\n🌡️ 类别4: 舒适度评估")
    print("-" * 40)
    
    ask_question(
        "Is room K-C27-110 comfortable?",
        ["comfortable", "K-C27-110"]
    )
    
    ask_question(
        "Rate this air quality: 25°C, 70% humidity, 900ppm CO2",
        ["good", "acceptable", "poor"]
    )
    
    print("\n🔥 类别5: 专业判断（展示训练效果）")
    print("-" * 40)
    
    ask_question(
        "CO2 400ppm - good or bad?",
        ["good", "normal", "excellent"]
    )
    
    ask_question(
        "What happens when CO2 is 1200ppm?",
        ["high", "poor", "ventilation", "complaints"]
    )
    
    print("\n📈 演示总结")
    print("=" * 60)
    print("✅ 最强表现: 专业知识问答，准确识别IAQ四要素")
    print("✅ 良好表现: 房间数据查询，能识别具体房间号")  
    print("✅ 可接受表现: 舒适度评估，基本判断正确")
    print("⚠️  需要改进: 数值计算，复杂推理")
    print("\n🎯 推荐演示顺序:")
    print("1. What affects indoor air quality? (展示专业知识)")
    print("2. What is the CO2 in room K-C27-106? (展示数据查询)")
    print("3. Compare CO2 between K-C27-106 and K-C27-107 (展示比较分析)")
    print("4. Is room K-C27-110 comfortable? (展示评估能力)")

if __name__ == "__main__":
    main()