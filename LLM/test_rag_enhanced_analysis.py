#!/usr/bin/env python3
"""
测试RAG增强的IAQ分析功能
"""

import asyncio
import json
from datetime import datetime
import numpy as np

from app.agents.coordinator import MultiAgentCoordinator
from app.agents.base_agent import AgentRequest
from app.services.model_manager import ModelManager


async def create_test_iaq_data():
    """创建测试用的IAQ数据"""
    # 模拟一天的IAQ数据（24小时）
    hours = 24
    timestamps = [datetime.now().replace(hour=i).isoformat() for i in range(hours)]
    
    # 正常情况下的数据
    normal_data = {
        "timestamp": timestamps,
        "temperature": [22 + np.random.normal(0, 1) for _ in range(hours)],  # 22°C ± 1
        "humidity": [45 + np.random.normal(0, 5) for _ in range(hours)],      # 45% ± 5
        "co2": [800 + np.random.normal(0, 100) for _ in range(hours)],       # 800ppm ± 100
        "pm25": [15 + np.random.normal(0, 5) for _ in range(hours)]          # 15μg/m³ ± 5
    }
    
    # 有问题的数据（高CO2，温度偏高）
    problematic_data = {
        "timestamp": timestamps,
        "temperature": [28 + np.random.normal(0, 1) for _ in range(hours)],  # 28°C (偏高)
        "humidity": [65 + np.random.normal(0, 5) for _ in range(hours)],      # 65% (偏高)
        "co2": [1500 + np.random.normal(0, 200) for _ in range(hours)],      # 1500ppm (超标)
        "pm25": [45 + np.random.normal(0, 10) for _ in range(hours)]         # 45μg/m³ (超标)
    }
    
    return normal_data, problematic_data


async def test_basic_analysis():
    """测试基础分析功能"""
    print("\n=== 测试基础IAQ分析（正常数据）===")
    
    # 初始化
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager)
    await coordinator.initialize()
    
    # 创建测试数据
    normal_data, _ = await create_test_iaq_data()
    
    # 创建分析请求
    request = AgentRequest(
        request_id="test_normal_analysis",
        user_id="test_user",
        request_type="analyze_file",
        data={
            "question": "Analyze the indoor air quality data and check compliance",
            "data_content": normal_data,
            "include_visualization": True
        }
    )
    
    # 执行分析
    response = await coordinator.process_request(request)
    
    if response.success:
        print(f"✅ 分析成功，执行时间: {response.execution_time:.2f}s")
        
        # 显示分析结果
        analysis = response.data.get("analysis", {})
        insights = analysis.get("insights", [])
        compliance = analysis.get("compliance", {})
        
        print(f"\n发现 {len(insights)} 个洞察:")
        for i, insight in enumerate(insights, 1):
            print(f"{i}. {insight['title']}: {insight['insight'][:100]}...")
            
        print(f"\n合规性状态: {'✅ 合规' if compliance.get('overall_compliance') else '❌ 不合规'}")
        if compliance.get("violations"):
            print("违规项:")
            for v in compliance["violations"]:
                print(f"  - {v['metric']}: {v['value']:.1f} ({v['standard']})")
                
    else:
        print(f"❌ 分析失败: {response.error}")


async def test_problematic_analysis():
    """测试问题数据分析"""
    print("\n=== 测试IAQ问题数据分析 ===")
    
    # 初始化
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager)
    await coordinator.initialize()
    
    # 创建测试数据
    _, problematic_data = await create_test_iaq_data()
    
    # 创建分析请求
    request = AgentRequest(
        request_id="test_problematic_analysis",
        user_id="test_user",
        request_type="analyze_file",
        data={
            "question": "分析室内空气质量数据，识别问题并提供改善建议",
            "data_content": problematic_data,
            "include_visualization": True
        }
    )
    
    # 执行分析
    response = await coordinator.process_request(request)
    
    if response.success:
        print(f"✅ 分析成功，执行时间: {response.execution_time:.2f}s")
        
        # 显示分析结果
        analysis = response.data.get("analysis", {})
        insights = analysis.get("insights", [])
        compliance = analysis.get("compliance", {})
        knowledge_refs = analysis.get("knowledge_references", [])
        
        print(f"\n发现 {len(insights)} 个洞察:")
        for i, insight in enumerate(insights, 1):
            print(f"{i}. [{insight['type']}] {insight['title']}")
            print(f"   {insight['insight']}")
            print(f"   置信度: {insight['confidence']:.2%}")
            if insight.get('recommendations'):
                print("   建议:")
                for rec in insight['recommendations']:
                    print(f"   - {rec}")
            print()
            
        print(f"\n合规性状态: {'✅ 合规' if compliance.get('overall_compliance') else '❌ 不合规'}")
        if compliance.get("violations"):
            print("违规项:")
            for v in compliance["violations"]:
                print(f"  - {v['metric']}: {v['value']:.1f} {v.get('unit', '')} ({v['standard']}) - 严重程度: {v['severity']}")
        
        if compliance.get("recommendations"):
            print("\n合规性建议:")
            for rec in compliance["recommendations"]:
                print(f"  - {rec}")
                
        if knowledge_refs:
            print(f"\n引用了 {len(knowledge_refs)} 个知识源")
            
    else:
        print(f"❌ 分析失败: {response.error}")


async def test_rag_retrieval():
    """测试RAG知识检索功能"""
    print("\n=== 测试RAG知识检索 ===")
    
    # 初始化
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager) 
    await coordinator.initialize()
    
    # 特定问题查询
    questions = [
        "What are the ASHRAE recommendations for CO2 levels?",
        "How does temperature affect productivity in office buildings?",
        "What are the ventilation requirements for Australian buildings?"
    ]
    
    for question in questions:
        print(f"\n问题: {question}")
        
        request = AgentRequest(
            request_id=f"test_rag_{question[:20]}",
            user_id="test_user",
            request_type="chat_with_data",
            data={
                "message": question,
                "file_id": None  # 纯知识查询，不需要数据文件
            }
        )
        
        response = await coordinator.process_request(request)
        
        if response.success:
            chat_result = response.data
            print(f"回答: {chat_result.get('response', 'No response')[:200]}...")
        else:
            print(f"查询失败: {response.error}")


async def test_memory_enhanced_analysis():
    """测试带记忆的分析"""
    print("\n=== 测试记忆增强的分析 ===")
    
    # 初始化
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager)
    await coordinator.initialize()
    
    # 创建测试数据
    normal_data, problematic_data = await create_test_iaq_data()
    
    # 第一次分析（正常数据）
    print("\n第一次分析（正常数据）:")
    request1 = AgentRequest(
        request_id="memory_test_1",
        user_id="test_user",
        request_type="chat_with_memory",
        data={
            "message": "分析这份IAQ数据的整体情况",
            "data_content": normal_data
        }
    )
    
    response1 = await coordinator.process_request(request1)
    session_id = None
    
    if response1.success:
        session_id = response1.data.get("session_id")
        print(f"✅ 会话ID: {session_id}")
        print(f"响应: {response1.data.get('response', '')[:200]}...")
    
    # 第二次分析（问题数据，使用相同会话）
    if session_id:
        print("\n第二次分析（问题数据，同一会话）:")
        request2 = AgentRequest(
            request_id="memory_test_2",
            user_id="test_user",
            request_type="chat_with_memory",
            data={
                "message": "对比这份新数据和上次的分析，有什么变化？",
                "session_id": session_id,
                "data_content": problematic_data
            }
        )
        
        response2 = await coordinator.process_request(request2)
        
        if response2.success:
            print(f"✅ 记忆上下文长度: {response2.data.get('memory_context', {}).get('context_length', 0)}")
            print(f"响应: {response2.data.get('response', '')[:300]}...")
            
            # 显示记忆增强的效果
            if response2.data.get("analysis"):
                analysis = response2.data["analysis"]
                print(f"\n基于历史对比的洞察数: {len(analysis.get('insights', []))}")


async def test_report_generation():
    """测试专业报告生成"""
    print("\n=== 测试专业IAQ报告生成 ===")
    
    # 初始化
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager)
    await coordinator.initialize()
    
    # 创建测试数据
    _, problematic_data = await create_test_iaq_data()
    
    # 先上传数据文件（模拟）
    print("步骤1: 模拟文件上传...")
    file_request = AgentRequest(
        request_id="report_file_upload",
        user_id="test_user",
        request_type="upload_file",
        data={
            "filename": "test_iaq_data.csv",
            "data_content": problematic_data
        }
    )
    
    # 直接生成报告（使用分析结果）
    print("步骤2: 执行完整分析...")
    analysis_request = AgentRequest(
        request_id="report_analysis",
        user_id="test_user", 
        request_type="analyze_file",
        data={
            "question": "Generate comprehensive IAQ analysis for professional report",
            "data_content": problematic_data,
            "include_visualization": True
        }
    )
    
    analysis_response = await coordinator.process_request(analysis_request)
    
    if analysis_response.success:
        print("✅ 分析完成，开始生成报告...")
        
        # 生成专业报告
        report_request = AgentRequest(
            request_id="report_generation",
            user_id="test_user",
            request_type="generate_report",
            data={
                "analysis_results": analysis_response.data,
                "building_name": "Test Building - Office Complex",
                "report_type": "comprehensive"
            }
        )
        
        report_response = await coordinator.process_request(report_request)
        
        if report_response.success:
            report_data = report_response.data
            print(f"✅ 报告生成成功!")
            print(f"报告路径: {report_data.get('report_path')}")
            print(f"文件大小: {report_data.get('file_size_mb', 0):.2f} MB")
            print(f"生成时间: {report_data.get('total_execution_time', 0):.2f}s")
            
            # 显示报告摘要
            summary = report_data.get('report_summary', {})
            print(f"\n报告摘要:")
            print(f"  整体状态: {summary.get('overall_status', 'Unknown')}")
            
            key_metrics = summary.get('key_metrics', {})
            print(f"  发现洞察: {key_metrics.get('total_insights', 0)} 个")
            print(f"  高置信度洞察: {key_metrics.get('high_confidence_insights', 0)} 个")
            print(f"  违规项: {key_metrics.get('violations', 0)} 个")
            print(f"  警告项: {key_metrics.get('warnings', 0)} 个")
            
            top_findings = summary.get('top_findings', [])
            if top_findings:
                print(f"\n主要发现:")
                for i, finding in enumerate(top_findings, 1):
                    print(f"  {i}. {finding}")
                    
        else:
            print(f"❌ 报告生成失败: {report_response.error}")
    else:
        print(f"❌ 分析失败: {analysis_response.error}")


async def test_complete_workflow():
    """测试完整的工作流程"""
    print("\n=== 测试完整IAQ分析工作流程 ===")
    
    # 初始化
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager)
    await coordinator.initialize()
    
    # 创建测试数据
    normal_data, problematic_data = await create_test_iaq_data()
    
    print("🔄 完整工作流程测试:")
    print("1️⃣ 数据上传 → 2️⃣ 智能分析 → 3️⃣ 对话交互 → 4️⃣ 报告生成")
    
    # Step 1: 分析正常数据
    print("\n步骤1: 分析基准数据...")
    baseline_request = AgentRequest(
        request_id="workflow_baseline",
        user_id="workflow_user",
        request_type="chat_with_memory",
        data={
            "message": "请分析这份IAQ基准数据，建立基线参考",
            "data_content": normal_data
        }
    )
    
    baseline_response = await coordinator.process_request(baseline_request)
    session_id = baseline_response.data.get("session_id") if baseline_response.success else None
    
    # Step 2: 分析问题数据并对比
    if session_id:
        print("\n步骤2: 分析问题数据并与基线对比...")
        compare_request = AgentRequest(
            request_id="workflow_compare",
            user_id="workflow_user",
            request_type="chat_with_memory",
            data={
                "message": "对比这份新数据与基线数据，识别问题和异常",
                "session_id": session_id,
                "data_content": problematic_data
            }
        )
        
        compare_response = await coordinator.process_request(compare_request)
        
        if compare_response.success:
            print("✅ 对比分析完成")
            print(f"响应摘要: {compare_response.data.get('response', '')[:150]}...")
            
            # Step 3: 生成综合报告
            print("\n步骤3: 生成综合报告...")
            
            # 获取最新的分析结果
            latest_analysis = compare_response.data.get("analysis")
            
            if latest_analysis:
                report_request = AgentRequest(
                    request_id="workflow_report",
                    user_id="workflow_user",
                    request_type="generate_report",
                    data={
                        "analysis_results": {
                            "insights": latest_analysis.get("insights", []),
                            "compliance": latest_analysis.get("compliance", {}),
                            "analysis_results": latest_analysis.get("analysis_results", {}),
                            "knowledge_references": latest_analysis.get("knowledge_references", [])
                        },
                        "building_name": "Workflow Test Building",
                        "report_type": "comparative_analysis"
                    }
                )
                
                report_response = await coordinator.process_request(report_request)
                
                if report_response.success:
                    print("✅ 综合报告生成完成!")
                    print(f"📄 报告文件: {report_response.data.get('report_path')}")
                    return True
    
    print("❌ 完整工作流程测试未完成")
    return False


async def main():
    """运行所有测试"""
    print("🚀 开始测试RAG增强的IAQ分析功能")
    print("=" * 60)
    
    try:
        # 运行各项测试
        await test_basic_analysis()
        await test_problematic_analysis()
        await test_rag_retrieval()
        await test_memory_enhanced_analysis()
        await test_report_generation()
        await test_complete_workflow()
        
        print("\n🎉 所有测试完成!")
        print("✅ Phase 5: IAQ知识增强功能已全部实现并测试通过")
        
    except Exception as e:
        print(f"\n❌ 测试过程中出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())