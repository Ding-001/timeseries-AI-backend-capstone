#!/usr/bin/env python3
"""
简化快速测试训练脚本
绕过复杂的配置和日志问题
"""

import os
import sys
import logging
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def quick_test():
    """简化快速测试"""
    logger.info("🚀 开始简化快速测试")
    
    try:
        # 1. 测试数据加载
        logger.info("📊 测试数据加载...")
        from data.data_loader import IAQDataLoader
        
        loader = IAQDataLoader()
        df = loader.load_data(days=7)  # 仅加载7天数据进行快速测试
        logger.info(f"   数据加载成功: {len(df)} 条记录")
        
        # 2. 测试预处理
        logger.info("🔧 测试数据预处理...")
        from data.preprocessor import IAQDataPreprocessor
        
        preprocessor = IAQDataPreprocessor()
        df_processed = preprocessor.fit_transform(df)
        logger.info(f"   预处理成功: {df_processed.shape}")
        
        # 3. 测试基本特征工程
        logger.info("⚙️ 测试特征工程...")
        import numpy as np
        
        # 添加基本时间特征
        df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
        df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
        
        logger.info(f"   特征工程完成: {df_processed.shape[1]} 个特征")
        
        # 4. 测试基本统计
        logger.info("📈 基本数据统计:")
        logger.info(f"   CO2: 平均 {df_processed['co2'].mean():.1f}, 标准差 {df_processed['co2'].std():.1f}")
        logger.info(f"   温度: 平均 {df_processed['temperature'].mean():.1f}, 标准差 {df_processed['temperature'].std():.1f}")
        logger.info(f"   湿度: 平均 {df_processed['humidity'].mean():.1f}, 标准差 {df_processed['humidity'].std():.1f}")
        logger.info(f"   房间数量: {df_processed['space_identifier'].nunique()}")
        
        # 5. 验证数据质量
        logger.info("✅ 数据质量检查:")
        null_counts = df_processed.isnull().sum()
        logger.info(f"   缺失值总计: {null_counts.sum()}")
        
        if null_counts.sum() == 0:
            logger.info("   ✅ 无缺失值")
        else:
            logger.info(f"   ⚠️ 存在缺失值: {null_counts[null_counts > 0]}")
        
        # 6. 检查时间序列连续性
        logger.info("🕒 时间序列连续性检查:")
        time_diff = df_processed['time_idx'].diff().dropna()
        logger.info(f"   时间步差异: 最小 {time_diff.min()}, 最大 {time_diff.max()}, 平均 {time_diff.mean():.2f}")
        
        # 7. 模拟训练准备
        logger.info("🧠 模拟训练环境检查:")
        
        # 检查PyTorch可用性
        import torch
        logger.info(f"   PyTorch版本: {torch.__version__}")
        logger.info(f"   CUDA可用: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            logger.info(f"   CUDA设备: {torch.cuda.get_device_name()}")
        
        # 检查Lightning可用性
        import pytorch_lightning as pl
        logger.info(f"   PyTorch Lightning版本: {pl.__version__}")
        
        # 检查关键模块
        from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet
        logger.info("   ✅ PyTorch Forecasting模块可用")
        
        # 8. 生成测试报告
        test_report = {
            'test_type': 'simplified_quick_test',
            'timestamp': datetime.now().isoformat(),
            'data_records': len(df_processed),
            'data_shape': df_processed.shape,
            'rooms_count': df_processed['space_identifier'].nunique(),
            'time_range_hours': (df_processed['time_idx'].max() - df_processed['time_idx'].min()),
            'missing_values': null_counts.sum(),
            'pytorch_available': True,
            'cuda_available': torch.cuda.is_available(),
            'success': True
        }
        
        logger.info("✅ 简化快速测试完成!")
        logger.info("=" * 50)
        logger.info("测试摘要:")
        logger.info(f"  数据记录: {test_report['data_records']}")
        logger.info(f"  数据形状: {test_report['data_shape']}")
        logger.info(f"  房间数量: {test_report['rooms_count']}")
        logger.info(f"  时间跨度: {test_report['time_range_hours']} 小时")
        logger.info(f"  CUDA可用: {test_report['cuda_available']}")
        logger.info("=" * 50)
        
        return test_report
        
    except Exception as e:
        logger.error(f"❌ 简化快速测试失败: {e}")
        return {'success': False, 'error': str(e)}

if __name__ == "__main__":
    result = quick_test()
    if result.get('success'):
        print("\n🎉 快速测试成功! 所有基础组件正常工作。")
        print("可以继续进行完整的训练流程测试。")
        sys.exit(0)
    else:
        print(f"\n❌ 快速测试失败: {result.get('error')}")
        sys.exit(1)