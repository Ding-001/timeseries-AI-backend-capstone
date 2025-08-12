#!/usr/bin/env python3
"""
IAQ LLM demonstration best Q&A examples
Test specific questions from training data, showcasing the model's strongest capabilities
"""

from openai import OpenAI
import time

# Connect to local API
client = OpenAI(
    api_key="test",
    base_url="https://else-ricky-image-plain.trycloudflare.com/v1"
)

def ask_question(question, expected_keywords=None):
    """Test single question and analyze answer quality"""
    print(f"\nQuestion: {question}")
    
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
        
        print(f"Answer: {answer}")
        print(f"Response time: {response_time:.2f}s")
        
        # Keyword matching evaluation
        if expected_keywords:
            found_keywords = []
            for keyword in expected_keywords:
                if keyword.lower() in answer.lower():
                    found_keywords.append(keyword)
            
            print(f"Matched keywords: {found_keywords} / {expected_keywords}")
            print(f"Match rate: {len(found_keywords)}/{len(expected_keywords)}")
        
        return answer, response_time
        
    except Exception as e:
        print(f"Error: {e}")
        return None, 0

def main():
    print("IAQ LLM Best Demo Q&A Test")
    print("=" * 60)
    
    # Categorize and display different types of best questions
    
    print("\nCategory 1: Professional Knowledge Q&A (Best Performance)")
    print("-" * 40)
    
    ask_question(
        "What affects indoor air quality?", 
        ["CO2", "Temperature", "Humidity", "Occupancy"]
    )
    
    ask_question(
        "Why is ventilation important for IAQ?",
        ["CO2", "air", "ventilation"]
    )
    
    print("\nCategory 2: Room Data Queries (Training Data Supported)")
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
    
    print("\nCategory 3: Room Comparison Analysis")
    print("-" * 40)
    
    ask_question(
        "Compare CO2 between K-C27-106 and K-C27-107",
        ["K-C27-106", "K-C27-107", "CO2"]
    )
    
    ask_question(
        "Which room has better air quality?",
        ["room", "air quality"]
    )
    
    print("\nCategory 4: Comfort Assessment")
    print("-" * 40)
    
    ask_question(
        "Is room K-C27-110 comfortable?",
        ["comfortable", "K-C27-110"]
    )
    
    ask_question(
        "Rate this air quality: 25°C, 70% humidity, 900ppm CO2",
        ["good", "acceptable", "poor"]
    )
    
    print("\nCategory 5: Professional Judgment (Show Training Effect)")
    print("-" * 40)
    
    ask_question(
        "CO2 400ppm - good or bad?",
        ["good", "normal", "excellent"]
    )
    
    ask_question(
        "What happens when CO2 is 1200ppm?",
        ["high", "poor", "ventilation", "complaints"]
    )
    
    print("\nDemo Summary")
    print("=" * 60)
    print("Strongest performance: Professional knowledge Q&A, accurately identify IAQ four elements")
    print("Good performance: Room data queries, can identify specific room numbers")  
    print("Acceptable performance: Comfort assessment, basic judgment correct")
    print("Needs improvement: Numerical calculations, complex reasoning")
    print("\nRecommended demo order:")
    print("1. What affects indoor air quality? (Show professional knowledge)")
    print("2. What is the CO2 in room K-C27-106? (Show data query)")
    print("3. Compare CO2 between K-C27-106 and K-C27-107 (Show comparative analysis)")
    print("4. Is room K-C27-110 comfortable? (Show assessment capability)")

if __name__ == "__main__":
    main()