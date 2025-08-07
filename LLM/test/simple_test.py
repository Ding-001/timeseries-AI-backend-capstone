#!/usr/bin/env python3
"""
Simple IAQ LLM Test - Quick Validation
"""
import requests
import time
from datetime import datetime

def test_api(question, expected_keywords=None):
    """Simple API test"""
    start_time = time.time()
    
    try:
        response = requests.post("http://localhost:8090/v1/chat/completions", 
            json={
                "model": "iaq-model",
                "messages": [{"role": "user", "content": question}],
                "max_tokens": 100,
                "temperature": 0.1
            }, timeout=10)
        
        response_time = time.time() - start_time
        
        if response.status_code == 200:
            answer = response.json()["choices"][0]["message"]["content"]
            
            # Check keywords if provided
            score = 0
            if expected_keywords:
                found = sum(1 for kw in expected_keywords if kw.lower() in answer.lower())
                score = found / len(expected_keywords)
            
            return {
                "passed": response_time < 5.0 and len(answer) > 10,
                "answer": answer,
                "time": f"{response_time:.2f}s",
                "score": f"{score:.1f}" if expected_keywords else "N/A"
            }
        else:
            return {"passed": False, "answer": f"API Error {response.status_code}", "time": "N/A", "score": "0"}
            
    except Exception as e:
        return {"passed": False, "answer": f"Error: {e}", "time": "N/A", "score": "0"}

def run_tests():
    print("🧪 IAQ LLM Quick Test")
    print("=" * 40)
    
    # Test cases: [question, expected_keywords]
    tests = [
        # IAQ Knowledge (12 tests)
        ["What does CO2 400ppm mean?", ["good", "normal", "outdoor"]],
        ["What happens when CO2 is 1200ppm?", ["high", "poor", "ventilation"]],
        ["What affects indoor air quality?", ["CO2", "temperature", "humidity"]],
        ["What is the ideal CO2 level indoors?", ["400", "800", "below", "ppm"]],
        ["Why is ventilation important for IAQ?", ["fresh", "air", "CO2", "outdoor"]],
        ["What does 50% humidity mean?", ["moisture", "water", "comfortable", "air"]],
        ["Is 30% humidity too low?", ["dry", "low", "uncomfortable", "skin"]],
        ["What temperature is comfortable indoors?", ["20", "22", "24", "celsius"]],
        ["How does occupancy affect air quality?", ["people", "breathing", "CO2", "increase"]],
        ["What is the difference between CO2 and CO?", ["carbon dioxide", "carbon monoxide", "different"]],
        ["Why monitor indoor air quality?", ["health", "comfort", "productivity", "well-being"]],
        ["What causes poor indoor air quality?", ["poor", "ventilation", "high", "CO2", "pollution"]],
        
        # Data Analysis (12 tests)
        ["Is CO2 800ppm good or bad?", ["acceptable", "moderate", "ok", "reasonable"]],
        ["Room A: 600ppm CO2, Room B: 1000ppm CO2. Which is better?", ["room a", "better", "lower"]],
        ["Temperature 28°C - comfortable or not?", ["warm", "high", "uncomfortable", "hot"]],
        ["If CO2 rises from 400 to 1000ppm, what's happening?", ["increasing", "rising", "worse", "people"]],
        ["Humidity 80% and temperature 25°C - how do you feel?", ["sticky", "uncomfortable", "humid", "muggy"]],
        ["Which is worse: 1500ppm CO2 or 35°C temperature?", ["both", "bad", "high", "concerning"]],
        ["CO2 trend: 400→600→800→1000ppm. What's the pattern?", ["increasing", "rising", "upward", "trend"]],
        ["Room conditions: 22°C, 45% humidity, 500ppm CO2. Overall assessment?", ["good", "comfortable", "acceptable", "fine"]],
        ["Alert: CO2 2000ppm detected. What should be done?", ["ventilation", "open", "windows", "urgent", "high"]],
        ["Compare: Room 1 has 600ppm CO2, Room 2 has 1200ppm CO2", ["room 1", "better", "lower", "good"]],
        ["If humidity drops from 60% to 20%, what happens?", ["dry", "drop", "low", "uncomfortable"]],
        ["Rate this air quality: 25°C, 70% humidity, 900ppm CO2", ["moderate", "acceptable", "ok", "average"]],
        
        # Room Data from Training (10 tests)
        ["What is the CO2 in room K-C27-106?", ["room", "K-C27-106", "CO2", "level"]],
        ["Analyze room K-C27-107 air quality", ["room", "K-C27-107", "air", "quality"]],
        ["How is the temperature in room K-C27-108?", ["room", "K-C27-108", "temperature"]],
        ["Compare CO2 between K-C27-106 and K-C27-107", ["compare", "CO2", "rooms", "between"]],
        ["What is the humidity level in room K-C27-109?", ["room", "K-C27-109", "humidity"]],
        ["Is room K-C27-110 comfortable?", ["room", "K-C27-110", "comfortable", "comfort"]],
        ["Show me the occupancy data for K-C27-106", ["room", "K-C27-106", "occupancy", "people"]],
        ["Which room has the best air quality?", ["room", "best", "air", "quality"]],
        ["Average temperature across all rooms", ["average", "temperature", "rooms", "all"]],
        ["Find the room with highest CO2", ["room", "highest", "CO2", "maximum"]],
        
        # Intent Recognition (10 tests)
        ["What is IAQ?", ["indoor", "air", "quality"]],
        ["Explain good air quality", ["good", "air", "quality", "explain"]],
        ["How to improve indoor air?", ["improve", "indoor", "air", "ventilation"]],
        ["What sensors measure IAQ?", ["sensors", "measure", "CO2", "temperature"]],
        ["Why is CO2 monitoring important?", ["CO2", "monitoring", "important", "health"]],
        ["What are IAQ standards?", ["standards", "guidelines", "limits", "levels"]],
        ["How often should air quality be checked?", ["often", "frequency", "monitor", "check"]],
        ["What causes high CO2 indoors?", ["causes", "high", "CO2", "people", "ventilation"]],
        ["Benefits of good indoor air quality", ["benefits", "good", "air", "health", "comfort"]],
        ["Signs of poor air quality", ["signs", "poor", "air", "symptoms", "stuffy"]],
        
        # Edge Cases (10 tests)
        ["Invalid room X-999 data", None],
        ["What is CO2 in room INVALID-123?", None],
        ["", None],  # Empty input
        ["asdfgh random text", None],  # Nonsense
        ["Room temperature -50 degrees", None],  # Impossible value
        ["CO2 level 50000 ppm", None],  # Extreme value
        ["Show me data for 999 rooms", None],  # Bulk invalid request
        ["What is the CO2?", ["CO2", "level", "measure"]],  # Incomplete question
        ["Room air bad why?", ["room", "air", "bad", "why"]],  # Poor grammar
        ["Temperature humidity CO2 occupancy all data everything", ["temperature", "humidity", "CO2", "occupancy"]]  # Overloaded request
    ]
    
    passed = 0
    total = len(tests)
    
    for i, (question, keywords) in enumerate(tests, 1):
        print(f"\n{i}. {question}")
        result = test_api(question, keywords)
        
        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        print(f"   {status} | Time: {result['time']} | Score: {result['score']}")
        print(f"   Answer: {result['answer'][:80]}{'...' if len(result['answer']) > 80 else ''}")
        
        if result["passed"]:
            passed += 1
    
    print(f"\n{'='*40}")
    print(f"📊 RESULTS: {passed}/{total} tests passed ({passed/total:.1%})")
    
    # Save simple report
    with open("test_results.md", "w") as f:
        f.write(f"# IAQ LLM Test Results\n\n")
        f.write(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Overall Score**: {passed}/{total} ({passed/total:.1%})\n\n")
        
        f.write("## Test Details\n\n")
        for i, (question, keywords) in enumerate(tests, 1):
            result = test_api(question, keywords)
            status = "✅ PASS" if result["passed"] else "❌ FAIL"
            f.write(f"### {i}. {question}\n")
            f.write(f"- **Status**: {status}\n")
            f.write(f"- **Response Time**: {result['time']}\n")
            f.write(f"- **Keyword Score**: {result['score']}\n")
            f.write(f"- **Answer**: {result['answer']}\n\n")
    
    print("📄 Report saved to: test_results.md")

if __name__ == "__main__":
    run_tests()