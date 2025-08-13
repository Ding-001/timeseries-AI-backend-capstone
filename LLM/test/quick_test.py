#!/usr/bin/env python3
"""
Quick LLM Test - Simplified version for fast validation
"""
import requests
import time
from datetime import datetime

BASE_URL = "https://semester-nearly-cult-twelve.trycloudflare.com/v1"
MODEL_NAME = "iaq-model"

def test_basic_functionality():
    """Test basic API functionality"""
    print("Quick LLM Test")
    print("=" * 40)
    
    results = {}
    
    # 1. Test API availability
    try:
        response = requests.get(f"{BASE_URL}/models", timeout=10)
        api_available = response.status_code == 200
        results["api_available"] = api_available
        print(f"API Available: {'YES' if api_available else 'NO'}")
    except:
        results["api_available"] = False
        print("API Available: NO")
    
    # 2. Test basic chat completion
    try:
        payload = {
            "model": MODEL_NAME,
            "messages": [{"role": "user", "content": "What is IAQ?"}],
            "max_tokens": 50
        }
        start_time = time.time()
        response = requests.post(f"{BASE_URL}/chat/completions", json=payload, timeout=15)
        response_time = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            answer = data["choices"][0]["message"]["content"]
            chat_works = len(answer) > 10
            results["chat_completion"] = {"works": chat_works, "time": response_time, "answer": answer[:100]}
            print(f"Chat Completion: {'WORKS' if chat_works else 'FAIL'} ({response_time:.1f}s)")
            print(f"  Answer: {answer[:80]}...")
        else:
            results["chat_completion"] = {"works": False, "error": response.status_code}
            print(f"Chat Completion: FAIL (HTTP {response.status_code})")
    except Exception as e:
        results["chat_completion"] = {"works": False, "error": str(e)}
        print(f"Chat Completion: FAIL ({str(e)[:50]})")
    
    # 3. Test IAQ knowledge
    iaq_tests = [
        "What does CO2 400ppm mean?",
        "What affects indoor air quality?", 
        "What is the CO2 in room K-C27-106?"
    ]
    
    iaq_passed = 0
    for question in iaq_tests:
        try:
            payload = {
                "model": MODEL_NAME,
                "messages": [{"role": "user", "content": question}],
                "max_tokens": 50
            }
            response = requests.post(f"{BASE_URL}/chat/completions", json=payload, timeout=10)
            if response.status_code == 200:
                answer = response.json()["choices"][0]["message"]["content"]
                # Simple check: contains relevant keywords
                relevant = any(word in answer.lower() for word in ["co2", "air", "quality", "room", "temperature", "humidity"])
                if relevant and len(answer) > 10:
                    iaq_passed += 1
                    print(f"  PASS {question[:40]}...")
                else:
                    print(f"  FAIL {question[:40]}...")
            else:
                print(f"  FAIL {question[:40]}... (HTTP {response.status_code})")
        except:
            print(f"  FAIL {question[:40]}... (Error)")
    
    results["iaq_knowledge"] = {"passed": iaq_passed, "total": len(iaq_tests)}
    print(f"IAQ Knowledge: {iaq_passed}/{len(iaq_tests)} tests passed")
    
    # Overall assessment
    api_score = 100 if results["api_available"] else 0
    chat_score = 100 if results["chat_completion"]["works"] else 0
    iaq_score = (iaq_passed / len(iaq_tests)) * 100
    
    overall_score = (api_score + chat_score + iaq_score) / 3
    
    print(f"\n{'='*40}")
    print(f"QUICK TEST RESULTS")
    print(f"{'='*40}")
    print(f"API Availability:  {api_score:6.1f}%")
    print(f"Chat Completion:   {chat_score:6.1f}%") 
    print(f"IAQ Knowledge:     {iaq_score:6.1f}%")
    print(f"Overall Score:     {overall_score:6.1f}%")
    
    if overall_score >= 80:
        status = "EXCELLENT - Ready for deployment"
    elif overall_score >= 70:
        status = "GOOD - Minor issues"
    elif overall_score >= 60:
        status = "ACCEPTABLE - Some problems"
    else:
        status = "POOR - Major issues"
    
    print(f"Status: {status}")
    
    # Save report
    report = {
        "timestamp": datetime.now().isoformat(),
        "overall_score": overall_score,
        "detailed_results": results,
        "status": status
    }
    
    with open("quick_test_report.md", "w") as f:
        f.write(f"# LLM Quick Test Report\n\n")
        f.write(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Target**: {BASE_URL}\n")
        f.write(f"**Overall Score**: {overall_score:.1f}%\n")
        f.write(f"**Status**: {status}\n\n")
        f.write(f"## Test Results\n\n")
        f.write(f"- API Availability: {api_score:.1f}%\n")
        f.write(f"- Chat Completion: {chat_score:.1f}%\n") 
        f.write(f"- IAQ Knowledge: {iaq_score:.1f}%\n\n")
        
        if results["chat_completion"]["works"]:
            f.write(f"## Sample Response\n\n")
            f.write(f"**Question**: What is IAQ?\n\n")
            f.write(f"**Answer**: {results['chat_completion']['answer']}\n\n")
    
    print(f"\nReport saved: quick_test_report.md")
    return overall_score

if __name__ == "__main__":
    test_basic_functionality()