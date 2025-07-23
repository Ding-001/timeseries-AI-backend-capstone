"""
模型管理模块 - 简化版本
"""

import os
import json
import shutil
from datetime import datetime
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class ModelManager:
    """模型版本管理器"""
    
    def __init__(self, models_dir: str = "models"):
        self.models_dir = models_dir
        os.makedirs(models_dir, exist_ok=True)
        
    def register_model(self, model_path: str, metrics: Dict, version: str = None) -> str:
        """注册新模型版本"""
        if version is None:
            version = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 创建版本目录
        version_dir = os.path.join(self.models_dir, version)
        os.makedirs(version_dir, exist_ok=True)
        
        # 复制模型文件
        model_filename = os.path.basename(model_path)
        new_model_path = os.path.join(version_dir, model_filename)
        shutil.copy2(model_path, new_model_path)
        
        # 保存元数据
        metadata = {
            'version': version,
            'created_at': datetime.now().isoformat(),
            'model_path': new_model_path,
            'metrics': metrics,
            'status': 'registered'
        }
        
        metadata_path = os.path.join(version_dir, 'metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"模型版本 {version} 已注册")
        return version
    
    def list_models(self) -> List[Dict]:
        """列出所有模型版本"""
        models = []
        for version_dir in os.listdir(self.models_dir):
            metadata_path = os.path.join(self.models_dir, version_dir, 'metadata.json')
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                models.append(metadata)
        
        return sorted(models, key=lambda x: x['created_at'], reverse=True)
    
    def get_best_model(self, metric: str = 'overall_mape') -> Optional[Dict]:
        """获取最佳模型"""
        models = self.list_models()
        if not models:
            return None
        
        best_model = min(models, key=lambda x: x['metrics'].get(metric, float('inf')))
        return best_model

if __name__ == "__main__":
    # 测试模型管理器
    manager = ModelManager()
    
    # 模拟注册模型
    test_metrics = {
        'overall_mape': 14.07,
        'co2_mape': 24.01,
        'temperature_mape': 9.95
    }
    
    version = manager.register_model("checkpoints/best_model.ckpt", test_metrics)
    print(f"注册模型版本: {version}")
    
    # 列出模型
    models = manager.list_models()
    print(f"找到 {len(models)} 个模型版本")
    
    # 获取最佳模型
    best = manager.get_best_model()
    if best:
        print(f"最佳模型: {best['version']}, MAPE: {best['metrics']['overall_mape']}")