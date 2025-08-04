"""
测试基于历史数据的IAQ预测功能
"""

import asyncio
import json
from typing import Dict, List

from .predict_with_data import (
    predict_iaq_with_historical_data,
    analyze_prediction_question,
    build_prediction_prompt,
    parse_prediction_response,
    enhance_prediction_result
)

def test_question_analysis():
    """测试问题分析功能"""
    print("=== 测试问题分析 ===")
    
    test_questions = [
        "预测K-C27-101房间明天的CO2浓度",
        "预测温度变化趋势",
        "预测湿度",
        "预测占用率",
        "预测所有IAQ指标"
    ]
    
    for question in test_questions:
        room_info, metrics_info = analyze_prediction_question(question)
        print(f"问题: {question}")
        print(f"房间信息: {room_info}")
        print(f"指标信息: {metrics_info}")
        print("-" * 30)

def test_prediction_prompt():
    """测试预测prompt构建"""
    print("=== 测试预测Prompt构建 ===")
    
    # 模拟历史数据
    historical_data = [
        {"metric": "CO2", "value": 450, "space_identifier": "K-C27-101", "timeslot": "2025-01-20 10:00:00"},
        {"metric": "CO2", "value": 480, "space_identifier": "K-C27-101", "timeslot": "2025-01-20 11:00:00"},
        {"metric": "CO2", "value": 520, "space_identifier": "K-C27-101", "timeslot": "2025-01-20 12:00:00"},
        {"metric": "Temp", "value": 22.5, "space_identifier": "K-C27-101", "timeslot": "2025-01-20 10:00:00"},
        {"metric": "Temp", "value": 23.1, "space_identifier": "K-C27-101", "timeslot": "2025-01-20 11:00:00"},
        {"metric": "Humidity", "value": 55, "space_identifier": "K-C27-101", "timeslot": "2025-01-20 10:00:00"},
        {"metric": "Humidity", "value": 58, "space_identifier": "K-C27-101", "timeslot": "2025-01-20 11:00:00"},
    ]
    
    question = "预测明天K-C27-101房间的IAQ指标"
    
    prompt = build_prediction_prompt(question, historical_data)
    print("生成的Prompt:")
    print(prompt)
    print("\n" + "="*50 + "\n")

def test_response_parsing():
    """测试响应解析"""
    print("=== 测试响应解析 ===")
    
    test_responses = [
        # 正常JSON响应
        '{"predictions": {"Temp": {"values": [22.5, 23.1, 22.8, 23.5]}, "CO2": {"values": [450, 480, 520, 490]}, "Humidity": {"values": [55, 58, 62, 59]}, "Occupancy": {"values": [12, 15, 18, 14]}}}',
        
        # 带额外文字的响应
        '基于历史数据分析，预测结果如下：{"predictions": {"Temp": {"values": [22.5, 23.1, 22.8, 23.5]}, "CO2": {"values": [450, 480, 520, 490]}, "Humidity": {"values": [55, 58, 62, 59]}, "Occupancy": {"values": [12, 15, 18, 14]}}} 这些预测基于当前趋势。',
        
        # 无效响应
        '抱歉，我无法生成预测。'
    ]
    
    for i, response in enumerate(test_responses, 1):
        print(f"测试响应 {i}:")
        print(f"原始响应: {response}")
        
        result = parse_prediction_response(response, "测试问题")
        print(f"解析结果: {json.dumps(result, indent=2, ensure_ascii=False)}")
        print("-" * 30)

def test_enhance_prediction():
    """测试预测结果增强"""
    print("=== 测试预测结果增强 ===")
    
    base_result = {
        "predictions": {
            "Temp": {"values": [22.5, 23.1, 22.8, 23.5]},
            "CO2": {"values": [450, 480, 520, 490]},
            "Humidity": {"values": [55, 58, 62, 59]},
            "Occupancy": {"values": [12, 15, 18, 14]}
        }
    }
    
    historical_data = [
        {"metric": "CO2", "value": 450, "space_identifier": "K-C27-101"},
        {"metric": "Temp", "value": 22.5, "space_identifier": "K-C27-101"},
    ]
    
    test_questions = [
        "预测明天的IAQ",
        "预测下周的CO2浓度",
        "预测这个月的温度变化"
    ]
    
    for question in test_questions:
        enhanced = enhance_prediction_result(base_result, question, historical_data)
        print(f"问题: {question}")
        print(f"增强结果: {json.dumps(enhanced, indent=2, ensure_ascii=False)}")
        print("-" * 30)

async def test_full_prediction():
    """测试完整预测流程"""
    print("=== 测试完整预测流程 ===")
    
    test_questions = [
        "预测明天K-C27-101房间的CO2浓度",
        "预测温度变化趋势",
        "预测所有IAQ指标"
    ]
    
    for question in test_questions:
        print(f"\n测试问题: {question}")
        try:
            result = await predict_iaq_with_historical_data(
                question=question,
                model="gpt-4o"
            )
            
            print(f"预测结果: {json.dumps(result, indent=2, ensure_ascii=False)}")
            
        except Exception as e:
            print(f"预测失败: {e}")
        
        print("-" * 50)

def main():
    """主测试函数"""
    print("开始测试基于历史数据的IAQ预测功能...\n")
    
    # 测试各个组件
    test_question_analysis()
    test_prediction_prompt()
    test_response_parsing()
    test_enhance_prediction()
    
    # 测试完整流程（需要OpenAI API和数据库）
    print("是否要测试完整预测流程？(需要OpenAI API和数据库)")
    response = input("输入 'y' 继续: ")
    if response.lower() == 'y':
        asyncio.run(test_full_prediction())
    
    print("\n测试完成！")

if __name__ == "__main__":
    main() 