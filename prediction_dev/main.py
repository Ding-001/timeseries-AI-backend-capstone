#!/usr/bin/env python3
"""
TFT预测系统主入口
完整的数据拉取 → 预测 → 写入流程
"""

import os
import sys
import logging
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from predictor import TFTPredictor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """主函数：执行完整的预测流程"""
    logger.info("🚀 开始TFT预测流程...")
    logger.info(f"📅 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # 1. 初始化预测器
        logger.info("🔧 初始化TFT预测器...")
        predictor = TFTPredictor(model_path="checkpoints/best_model.ckpt")
        
        # 2. 执行完整预测流程：拉数据 → 预测 → 写入
        logger.info("⚡ 执行预测流程（数据拉取 → 预测 → 写入数据库）...")
        success = predictor.predict_and_save_batch(hours_of_history=48)
        
        # 3. 输出结果
        if success:
            logger.info("✅ 预测流程执行成功!")
            logger.info("📊 数据已成功写入预测表 iaq_predictions_v2")
        else:
            logger.error("❌ 预测流程执行失败!")
            return 1
            
    except Exception as e:
        logger.error(f"❌ 预测流程异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    logger.info("🎉 TFT预测流程完成!")
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)