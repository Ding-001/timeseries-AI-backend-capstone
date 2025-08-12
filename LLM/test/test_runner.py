#!/usr/bin/env python3
"""
Test Runner - Unified test execution and reporting
"""
import json
import time
from datetime import datetime
import argparse
import os

from test_api_compatibility import APICompatibilityTester
from test_iaq_knowledge import IAQKnowledgeTester  
from test_performance import PerformanceTester
from test_robustness import RobustnessTester
from test_config import PASS_THRESHOLD

class TestRunner:
    def __init__(self):
        self.results = {}
        self.start_time = None
        self.end_time = None
    
    def run_category(self, category):
        """Run specific test category"""
        print(f"\n{'='*60}")
        print(f"LLM TESTING - {category.upper()}")
        print(f"{'='*60}")
        
        if category == "api":
            tester = APICompatibilityTester()
            results, score = tester.run_all_tests()
            self.results["api_compatibility"] = {"results": results, "score": score}
        
        elif category == "knowledge":
            tester = IAQKnowledgeTester()
            results, score = tester.run_all_tests()
            self.results["iaq_knowledge"] = {"results": results, "score": score}
        
        elif category == "performance":
            tester = PerformanceTester()
            results, score = tester.run_all_tests()
            self.results["performance"] = {"results": results, "score": score}
        
        elif category == "robustness":
            tester = RobustnessTester()
            results, score = tester.run_all_tests()
            self.results["robustness"] = {"results": results, "score": score}
        
        else:
            print(f"Unknown category: {category}")
            return False
        
        return True
    
    def run_all_tests(self):
        """Run all test categories"""
        print(f"\n{'='*60}")
        print(f"LLM COMPREHENSIVE TESTING")
        print(f"Target: https://semester-nearly-cult-twelve.trycloudflare.com/v1")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        
        self.start_time = time.time()
        
        categories = ["api", "knowledge", "performance", "robustness"]
        
        for category in categories:
            success = self.run_category(category)
            if not success:
                print(f"Failed to run {category} tests")
                return False
            
            # Small delay between categories
            time.sleep(1)
        
        self.end_time = time.time()
        return True
    
    def generate_report(self):
        """Generate comprehensive test report"""
        if not self.results:
            print("No test results to report")
            return
        
        total_duration = self.end_time - self.start_time if self.end_time and self.start_time else 0
        
        print(f"\n{'='*60}")
        print(f"FINAL TEST REPORT")
        print(f"{'='*60}")
        
        # Calculate overall scores
        scores = {}
        total_weighted_score = 0
        weights = {"api_compatibility": 0.3, "iaq_knowledge": 0.4, "performance": 0.2, "robustness": 0.1}
        
        for category, data in self.results.items():
            score = data.get("score", 0)
            scores[category] = score
            total_weighted_score += score * weights.get(category, 0.25)
            
            # Check against thresholds
            threshold = PASS_THRESHOLD.get(category.replace("_", ""), 70)
            status = "PASS" if score >= threshold else "FAIL"
            print(f"{category.replace('_', ' ').title():20}: {score:6.1f}% {status} (threshold: {threshold}%)")
        
        print(f"\n{'Overall Score':20}: {total_weighted_score:6.1f}%")
        print(f"{'Test Duration':20}: {total_duration:6.1f}s")
        
        # Overall assessment
        if total_weighted_score >= 90:
            grade = "Excellent (A+)"
        elif total_weighted_score >= 80:
            grade = "Good (A)"
        elif total_weighted_score >= 70:
            grade = "Satisfactory (B+)"
        elif total_weighted_score >= 60:
            grade = "Acceptable (B)"
        else:
            grade = "Needs Improvement"
        
        print(f"{'Grade':20}: {grade}")
        
        # Save detailed report
        self.save_detailed_report(total_weighted_score, total_duration)
        
        return total_weighted_score
    
    def save_detailed_report(self, overall_score, duration):
        """Save detailed JSON and markdown reports"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create results directory
        os.makedirs("test_results", exist_ok=True)
        
        # JSON report for machine processing
        json_report = {
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": duration,
            "overall_score": overall_score,
            "category_scores": {k: v.get("score", 0) for k, v in self.results.items()},
            "detailed_results": self.results,
            "thresholds": PASS_THRESHOLD
        }
        
        json_file = f"test_results/llm_test_report_{timestamp}.json"
        with open(json_file, 'w') as f:
            json.dump(json_report, f, indent=2)
        
        # Markdown report for human reading
        md_file = f"test_results/llm_test_report_{timestamp}.md"
        with open(md_file, 'w') as f:
            f.write(f"# LLM Test Report\n\n")
            f.write(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\\n")
            f.write(f"**Target**: https://semester-nearly-cult-twelve.trycloudflare.com/v1\\n")
            f.write(f"**Duration**: {duration:.1f}s\\n")
            f.write(f"**Overall Score**: {overall_score:.1f}%\\n\\n")
            
            f.write(f"## Category Results\\n\\n")
            for category, data in self.results.items():
                score = data.get("score", 0)
                threshold = PASS_THRESHOLD.get(category.replace("_", ""), 70)
                status = "PASS" if score >= threshold else "FAIL"
                f.write(f"- **{category.replace('_', ' ').title()}**: {score:.1f}% {status}\\n")
            
            f.write(f"\\n## Summary\\n\\n")
            if overall_score >= 80:
                f.write(f"**System is ready for production deployment**\\n")
            elif overall_score >= 70:
                f.write(f"**System meets basic requirements with some improvements needed**\\n")
            else:
                f.write(f"**System needs significant improvements before deployment**\\n")
        
        print(f"\\nReports saved:")
        print(f"  - JSON: {json_file}")
        print(f"  - Markdown: {md_file}")

def main():
    parser = argparse.ArgumentParser(description="LLM Test Runner")
    parser.add_argument("--category", choices=["api", "knowledge", "performance", "robustness"],
                       help="Run specific test category")
    parser.add_argument("--report", action="store_true", help="Generate detailed report")
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    if args.category:
        # Run specific category
        success = runner.run_category(args.category)
        if success and args.report:
            runner.generate_report()
    else:
        # Run all tests
        success = runner.run_all_tests()
        if success:
            final_score = runner.generate_report()
            
            # Exit with appropriate code
            if final_score >= 70:
                exit(0)  # Success
            else:
                exit(1)  # Failure

if __name__ == "__main__":
    main()