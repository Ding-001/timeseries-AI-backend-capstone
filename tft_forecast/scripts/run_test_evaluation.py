#!/usr/bin/env python3
"""
运行测试集评估的独立脚本
使用统一的评估管理器，支持反标准化和规范化的文件组织
"""

import os
import sys
import pickle
import logging
from pathlib import Path

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pytorch_forecasting import TemporalFusionTransformer
from evaluation.evaluation_manager import EvaluationManager

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """主函数：运行测试集评估"""
    print("Starting independent test evaluation...")
    print("=" * 60)
    
    try:
        # 1. 初始化评估管理器
        manager = EvaluationManager()
        print("Evaluation manager initialized")
        
        # 2. 加载模型
        model_path = "checkpoints/best_model.ckpt"
        print(f"📁 加载模型: {model_path}")
        model = TemporalFusionTransformer.load_from_checkpoint(model_path)
        model.eval()
        print("Model loaded successfully")
        
        # 3. 加载测试数据集（优先使用真正的测试集）
        test_dataset_path = "checkpoints/test_dataset.pkl"
        fallback_path = "checkpoints/validation_dataset.pkl"
        
        if os.path.exists(test_dataset_path):
            dataset_path = test_dataset_path
            print(f"📁 加载测试数据集: {dataset_path}")
        else:
            dataset_path = fallback_path
            print(f"📁 加载验证数据集作为测试: {dataset_path}")
        
        with open(dataset_path, 'rb') as f:
            test_dataset = pickle.load(f)
        
        print(f"Dataset loaded successfully, sample count: {len(test_dataset)}")
        
        # 4. 执行评估（包含反标准化）
        evaluation_results = manager.evaluate_with_denormalization(
            model=model,
            test_dataset=test_dataset,
            evaluation_type="test"
        )
        
        # 5. 保存结果
        json_path, report_path = manager.save_evaluation_results(
            evaluation_results=evaluation_results,
            evaluation_type="test"
        )
        
        # 6. 显示总结
        print("\\n" + "=" * 60)
        print("Test evaluation completed!")
        print("=" * 60)
        
        print(f"\\n📊 性能摘要:")
        if evaluation_results.get('has_denormalization', False):
            print("   ✅ 已执行反标准化")
        else:
            print("   ⚠️ 未执行反标准化（使用标准化值）")
            
        print(f"   MAE: {evaluation_results.get('overall_mae', 'N/A'):.4f}")
        print(f"   RMSE: {evaluation_results.get('overall_rmse', 'N/A'):.4f}")
        print(f"   MAPE: {evaluation_results.get('overall_mape', 'N/A'):.2f}%")
        
        print(f"\\n📁 结果文件:")
        print(f"   JSON: {json_path}")
        print(f"   报告: {report_path}")
        
        # 7. 性能建议
        overall_mape = evaluation_results.get('overall_mape', float('inf'))
        print(f"\\n💡 性能评估:")
        if overall_mape < 10:
            print("   🎉 模型性能优秀，可以部署到生产环境")
        elif overall_mape < 20:
            print("   ✅ 模型性能良好，建议继续优化")
        else:
            print("   ⚠️ 模型性能需要改进，建议重新训练或调参")
            
        if not evaluation_results.get('has_denormalization', False):
            print("   🔧 建议检查标准化器配置以获得真实性能指标")
        
    except Exception as e:
        logger.error(f"❌ 测试评估失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())