#!/usr/bin/env python3
"""
Independent script to run test set evaluation
Uses unified evaluation manager, supports denormalization and standardized file organization
"""

import os
import sys
import pickle
import logging
from pathlib import Path

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pytorch_forecasting import TemporalFusionTransformer
from evaluation.evaluation_manager import EvaluationManager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Main function: Run test set evaluation"""
    print("Starting independent test evaluation...")
    print("=" * 60)
    
    try:
        # 1. Initialize evaluation manager
        manager = EvaluationManager()
        print("Evaluation manager initialized")
        
        # 2. Load model
        model_path = "checkpoints/best_model.ckpt"
        print(f"Loading model: {model_path}")
        model = TemporalFusionTransformer.load_from_checkpoint(model_path)
        model.eval()
        print("Model loaded successfully")
        
        # 3. Load test dataset (prioritize using actual test set)
        test_dataset_path = "checkpoints/test_dataset.pkl"
        fallback_path = "checkpoints/validation_dataset.pkl"
        
        if os.path.exists(test_dataset_path):
            dataset_path = test_dataset_path
            print(f"Loading test dataset: {dataset_path}")
        else:
            dataset_path = fallback_path
            print(f"Loading validation dataset as test: {dataset_path}")
        
        with open(dataset_path, 'rb') as f:
            test_dataset = pickle.load(f)
        
        print(f"Dataset loaded successfully, sample count: {len(test_dataset)}")
        
        # 4. Execute evaluation (including denormalization)
        evaluation_results = manager.evaluate_with_denormalization(
            model=model,
            test_dataset=test_dataset,
            evaluation_type="test"
        )
        
        # 5. Save results
        json_path, report_path = manager.save_evaluation_results(
            evaluation_results=evaluation_results,
            evaluation_type="test"
        )
        
        # 6. Display summary
        print("\\n" + "=" * 60)
        print("Test evaluation completed!")
        print("=" * 60)
        
        print(f"\\nPerformance Summary:")
        if evaluation_results.get('has_denormalization', False):
            print("   OK Denormalization executed")
        else:
            print("   WARNING Denormalization not executed (using normalized values)")
            
        print(f"   MAE: {evaluation_results.get('overall_mae', 'N/A'):.4f}")
        print(f"   RMSE: {evaluation_results.get('overall_rmse', 'N/A'):.4f}")
        print(f"   MAPE: {evaluation_results.get('overall_mape', 'N/A'):.2f}%")
        
        print(f"\\nResult files:")
        print(f"   JSON: {json_path}")
        print(f"   Report: {report_path}")
        
        # 7. Performance suggestions
        overall_mape = evaluation_results.get('overall_mape', float('inf'))
        print(f"\\nPerformance evaluation suggestion:")
        if overall_mape < 10:
            print("   SUCCESS Model performance is excellent, can be deployed to production environment")
        elif overall_mape < 20:
            print("   GOOD Model performance is good, recommend continue optimization")
        else:
            print("   WARNING Model performance needs improvement, recommend retraining or parameter tuning")
            
        if not evaluation_results.get('has_denormalization', False):
            print("   CONFIG Recommend checking normalizer configuration to get real performance metrics")
        
    except Exception as e:
        logger.error(f"Test evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())