"""
Model Management Module - Simplified Version
"""

import os
import json
import shutil
from datetime import datetime
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class ModelManager:
    """Model version manager"""
    
    def __init__(self, models_dir: str = "models"):
        self.models_dir = models_dir
        os.makedirs(models_dir, exist_ok=True)
        
    def register_model(self, model_path: str, metrics: Dict, version: str = None) -> str:
        """Register new model version"""
        if version is None:
            version = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Create version directory
        version_dir = os.path.join(self.models_dir, version)
        os.makedirs(version_dir, exist_ok=True)
        
        # Copy model files
        model_filename = os.path.basename(model_path)
        new_model_path = os.path.join(version_dir, model_filename)
        shutil.copy2(model_path, new_model_path)
        
        # Save metadata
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
        
        logger.info(f"Model version {version} registered")
        return version
    
    def list_models(self) -> List[Dict]:
        """List all model versions"""
        models = []
        for version_dir in os.listdir(self.models_dir):
            metadata_path = os.path.join(self.models_dir, version_dir, 'metadata.json')
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                models.append(metadata)
        
        return sorted(models, key=lambda x: x['created_at'], reverse=True)
    
    def get_best_model(self, metric: str = 'overall_mape') -> Optional[Dict]:
        """Get best model"""
        models = self.list_models()
        if not models:
            return None
        
        best_model = min(models, key=lambda x: x['metrics'].get(metric, float('inf')))
        return best_model

if __name__ == "__main__":
    # Test model manager
    manager = ModelManager()
    
    # Simulate model registration
    test_metrics = {
        'overall_mape': 14.07,
        'co2_mape': 24.01,
        'temperature_mape': 9.95
    }
    
    version = manager.register_model("checkpoints/best_model.ckpt", test_metrics)
    print(f"Registered model version: {version}")
    
    # List models
    models = manager.list_models()
    print(f"Found {len(models)} model versions")
    
    # Get best model
    best = manager.get_best_model()
    if best:
        print(f"Best model: {best['version']}, MAPE: {best['metrics']['overall_mape']}")