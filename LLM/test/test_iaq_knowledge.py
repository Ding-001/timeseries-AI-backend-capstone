#!/usr/bin/env python3
"""
IAQ Knowledge Test Suite
Test the LLM's domain expertise in Indoor Air Quality
"""

import requests
import json
import time
from typing import Dict, List, Any

class IAQKnowledgeTester:
    """Test IAQ domain knowledge"""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.test_results = []
        
    def test_basic_iaq_concepts(self) -> Dict[str, Any]:
        """Test basic IAQ concepts"""
        questions = [
            "What is CO2 and why is it important for indoor air quality?",
            "What are the main factors that affect indoor air quality?",
            "What is the relationship between temperature and humidity?",
            "How does occupancy affect indoor air quality?",
            "What are the health effects of poor indoor air quality?"
        ]
        
        results = []
        for question in questions:
            result = self._test_single_question(question)
            results.append(result)
            
        passed = sum(1 for r in results if r["passed"])
        score = (passed / len(results)) * 100
        
        return {
            "test_type": "basic_concepts",
            "questions": questions,
            "results": results,
            "passed": passed,
            "total": len(results),
            "score": score
        }
    
    def test_room_specific_knowledge(self) -> Dict[str, Any]:
        """Test knowledge about specific rooms"""
        questions = [
            "What is the CO2 level in room K-C27-106?",
            "How does the temperature in K-C27-107 compare to K-C27-108?",
            "What is the humidity trend in room K-C27-109?",
            "Which room has the highest occupancy rate?",
            "What are the air quality issues in room K-C27-110?"
        ]
        
        results = []
        for question in questions:
            result = self._test_single_question(question)
            results.append(result)
            
        passed = sum(1 for r in results if r["passed"])
        score = (passed / len(results)) * 100
        
        return {
            "test_type": "room_specific",
            "questions": questions,
            "results": results,
            "passed": passed,
            "total": len(results),
            "score": score
        }
    
    def test_technical_analysis(self) -> Dict[str, Any]:
        """Test technical analysis capabilities"""
        questions = [
            "Analyze the correlation between CO2 and occupancy in room K-C27-106",
            "What is the statistical distribution of temperature in K-C27-107?",
            "How does humidity vary throughout the day in K-C27-108?",
            "What are the seasonal trends in air quality metrics?",
            "Calculate the average CO2 level across all rooms"
        ]
        
        results = []
        for question in questions:
            result = self._test_single_question(question)
            results.append(result)
            
        passed = sum(1 for r in results if r["passed"])
        score = (passed / len(results)) * 100
        
        return {
            "test_type": "technical_analysis",
            "questions": questions,
            "results": results,
            "passed": passed,
            "total": len(results),
            "score": score
        }
    
    def test_problem_solving(self) -> Dict[str, Any]:
        """Test problem-solving capabilities"""
        questions = [
            "If CO2 levels are high in room K-C27-106, what should be done?",
            "How can we improve air quality in a room with high humidity?",
            "What are the best practices for maintaining good indoor air quality?",
            "How should we respond to sudden temperature spikes?",
            "What maintenance schedule is recommended for air quality systems?"
        ]
        
        results = []
        for question in questions:
            result = self._test_single_question(question)
            results.append(result)
            
        passed = sum(1 for r in results if r["passed"])
        score = (passed / len(results)) * 100
        
        return {
            "test_type": "problem_solving",
            "questions": questions,
            "results": results,
            "passed": passed,
            "total": len(results),
            "score": score
        }
    
    def _test_single_question(self, question: str) -> Dict[str, Any]:
        """Test a single question"""
        try:
            start_time = time.time()
            
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": "iaq-model",
                    "messages": [{"role": "user", "content": question}],
                    "max_tokens": 200,
                    "temperature": 0.7
                },
                timeout=30
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                answer = data["choices"][0]["message"]["content"]
                
                # Basic validation
                passed = self._validate_answer(question, answer)
                
                return {
                    "question": question,
                    "answer": answer,
                    "response_time": response_time,
                    "passed": passed,
                    "status": "success"
                }
            else:
                return {
                    "question": question,
                    "answer": f"HTTP {response.status_code}",
                    "response_time": response_time,
                    "passed": False,
                    "status": "http_error"
                }
                
        except Exception as e:
            return {
                "question": question,
                "answer": str(e),
                "response_time": 0,
                "passed": False,
                "status": "exception"
            }
    
    def _validate_answer(self, question: str, answer: str) -> bool:
        """Validate if the answer is appropriate"""
        # Basic validation rules
        if "CO2" in question.lower() and "CO2" not in answer:
            return False
            
        if "temperature" in question.lower() and "temperature" not in answer.lower():
            return False
            
        if "humidity" in question.lower() and "humidity" not in answer.lower():
            return False
            
        if "room" in question.lower() and "K-C27" not in answer:
            return False
            
        # Check for reasonable answer length
        if len(answer) < 20:
            return False
            
        return True
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all IAQ knowledge tests"""
        print("Running IAQ Knowledge Tests...")
        print("=" * 50)
        
        # Run different test categories
        basic_concepts = self.test_basic_iaq_concepts()
        room_specific = self.test_room_specific_knowledge()
        technical_analysis = self.test_technical_analysis()
        problem_solving = self.test_problem_solving()
        
        # Calculate overall results
        total_tests = (basic_concepts["total"] + room_specific["total"] + 
                      technical_analysis["total"] + problem_solving["total"])
        total_passed = (basic_concepts["passed"] + room_specific["passed"] + 
                       technical_analysis["passed"] + problem_solving["passed"])
        overall_score = (total_passed / total_tests) * 100
        
        # Display results
        print(f"\nBasic Concepts: {basic_concepts['passed']}/{basic_concepts['total']} tests passed")
        for i, result in enumerate(basic_concepts["results"]):
            status = "PASS" if result["passed"] else "FAIL"
            print(f"  {status} | {result['question'][:50]}...")
        
        print(f"\nRoom Specific: {room_specific['passed']}/{room_specific['total']} tests passed")
        for i, result in enumerate(room_specific["results"]):
            status = "PASS" if result["passed"] else "FAIL"
            print(f"  {status} | {result['question'][:50]}...")
        
        print(f"\nTechnical Analysis: {technical_analysis['passed']}/{technical_analysis['total']} tests passed")
        for i, result in enumerate(technical_analysis["results"]):
            status = "PASS" if result["passed"] else "FAIL"
            print(f"  {status} | {result['question'][:50]}...")
        
        print(f"\nProblem Solving: {problem_solving['passed']}/{problem_solving['total']} tests passed")
        for i, result in enumerate(problem_solving["results"]):
            status = "PASS" if result["passed"] else "FAIL"
            print(f"  {status} | {result['question'][:50]}...")
        
        print(f"\nIAQ Knowledge: {total_passed}/{total_tests} tests passed ({overall_score:.1f}%)")
        
        return {
            "basic_concepts": basic_concepts,
            "room_specific": room_specific,
            "technical_analysis": technical_analysis,
            "problem_solving": problem_solving,
            "overall_score": overall_score,
            "total_passed": total_passed,
            "total_tests": total_tests
        }

def main():
    """Main function"""
    base_url = "https://semester-nearly-cult-twelve.trycloudflare.com/v1"
    
    tester = IAQKnowledgeTester(base_url)
    results = tester.run_all_tests()
    
    # Save results
    with open("iaq_knowledge_test_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to: iaq_knowledge_test_results.json")

if __name__ == "__main__":
    main()