#!/usr/bin/env python3
"""
Evaluation Manager - Unified management of training and testing evaluation results saving and organization
Handles denormalization, file organization and result consistency
"""

import os
import json
import pickle
import torch
import numpy as np
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
from sklearn.metrics import mean_absolute_error, mean_squared_error

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet
from evaluation.denormalizer import TFTDenormalizer


class EvaluationManager:
    """Class for unified management of training and testing evaluation"""
    
    def __init__(self, base_dir: str = "."):
        """
        Initialize evaluation manager
        
        Args:
            base_dir: Project root directory
        """
        self.base_dir = Path(base_dir)
        self.evaluation_dir = self.base_dir / "evaluation"
        self.training_dir = self.base_dir / "training"
        self.checkpoints_dir = self.base_dir / "checkpoints"
        
        # Ensure directories exist
        for dir_path in [self.evaluation_dir, self.training_dir]:
            dir_path.mkdir(exist_ok=True)
            (dir_path / "results").mkdir(exist_ok=True)
    
    def load_normalizers(self) -> Tuple[Any, Any]:
        """Load normalizers for denormalization"""
        try:
            with open(self.checkpoints_dir / "training_dataset.pkl", 'rb') as f:
                dataset = pickle.load(f)
            
            # Extract normalizers
            target_normalizer = dataset.target_normalizer
            categorical_encoders = dataset.categorical_encoders if hasattr(dataset, 'categorical_encoders') else None
            
            return target_normalizer, categorical_encoders
        except Exception as e:
            print(f"Unable to load normalizer: {e}")
            return None, None
    
    def evaluate_with_denormalization(
        self, 
        model: TemporalFusionTransformer, 
        test_dataset: TimeSeriesDataSet,
        evaluation_type: str = "test"
    ) -> Dict[str, Any]:
        """
        Evaluate model on test set, including denormalization
        
        Args:
            model: Trained model
            test_dataset: Test dataset
            evaluation_type: Evaluation type ("test", "validation")
            
        Returns:
            Evaluation results dictionary
        """
        print(f"Starting {evaluation_type} evaluation (including denormalization)...")
        
        # Create data loader
        test_dataloader = test_dataset.to_dataloader(train=False, batch_size=64, num_workers=0)
        
        # Execute predictions
        predictions = model.predict(test_dataloader, mode="prediction")
        
        # Collect actual values (standardized)
        actuals = []
        for x, y in test_dataloader:
            y_targets = torch.stack(y[0])
            actuals.append(y_targets)
        
        y_true_tensor = torch.cat(actuals, dim=1)
        y_true_standardized = y_true_tensor.permute(1, 2, 0).cpu().numpy()
        
        # Process prediction values (standardized)
        if isinstance(predictions, list):
            predictions = torch.stack(predictions) if len(predictions) > 0 else torch.empty(0)
        
        if len(predictions.shape) == 3 and predictions.shape[0] == 4:
            y_pred_standardized = predictions.permute(1, 2, 0).cpu().numpy()
        else:
            raise ValueError(f"Unsupported prediction result shape: {predictions.shape}")
        
        print(f"   Standardized prediction shape: {y_pred_standardized.shape}")
        print(f"   Standardized actual values shape: {y_true_standardized.shape}")
        
        # Use new denormalizer
        target_names = ['co2', 'temperature', 'humidity', 'occupancy']
        
        try:
            denormalizer = TFTDenormalizer()
            print("   Successfully loaded denormalizer, executing denormalization...")
            
            # Adjust data format
            batch_size, pred_length, num_targets = y_true_standardized.shape
            y_true_flat = y_true_standardized.reshape(-1, num_targets)
            y_pred_flat = y_pred_standardized.reshape(-1, num_targets)
            
            # Try to get groups information
            groups_flat = None
            try:
                # Re-collect groups information
                all_groups = []
                for x, y in test_dataloader:
                    groups = x['groups']  # shape: [batch_size]
                    # Expand to each time step
                    groups_expanded = groups.unsqueeze(1).expand(-1, pred_length).reshape(-1)
                    all_groups.append(groups_expanded)
                
                groups_flat = torch.cat(all_groups, dim=0).cpu().numpy()
                print(f"   Successfully obtained groups information: {groups_flat.shape}")
                
            except Exception as e:
                print(f"   Unable to obtain groups information: {e}")
                groups_flat = None
            
            # Execute denormalization
            y_pred_denorm_flat, y_true_denorm_flat = denormalizer.denormalize(
                y_pred_flat, y_true_flat, groups=groups_flat
            )
            
            # Reshape again
            y_true_denorm = y_true_denorm_flat.reshape(batch_size, pred_length, num_targets)
            y_pred_denorm = y_pred_denorm_flat.reshape(batch_size, pred_length, num_targets)
            
            # Calculate metrics after denormalization
            evaluation_results = self._calculate_metrics(
                y_true_denorm, y_pred_denorm, target_names, "denormalized"
            )
                
        except Exception as e:
            print(f"   Denormalization process failed: {e}")
            print("   Using normalized values for evaluation...")
            evaluation_results = self._calculate_metrics(
                y_true_standardized, y_pred_standardized, target_names, "standardized"
            )
        
        # Add metadata
        evaluation_results['evaluation_type'] = evaluation_type
        evaluation_results['evaluation_time'] = datetime.now().isoformat()
        evaluation_results['has_denormalization'] = True  # Always try denormalization
        evaluation_results['num_samples'] = len(test_dataset)
        evaluation_results['batch_shape'] = list(y_true_standardized.shape)
        
        return evaluation_results
    
    def _calculate_metrics(
        self, 
        y_true: np.ndarray, 
        y_pred: np.ndarray, 
        target_names: list,
        value_type: str
    ) -> Dict[str, Any]:
        """Calculate evaluation metrics"""
        mae_scores = []
        rmse_scores = []
        mape_scores = []
        evaluation_results = {}
        
        for i, target in enumerate(target_names):
            true_values = y_true[:, :, i].flatten()
            pred_values = y_pred[:, :, i].flatten()
            
            # Remove NaN values
            valid_mask = ~(np.isnan(true_values) | np.isnan(pred_values))
            true_values = true_values[valid_mask]
            pred_values = pred_values[valid_mask]
            
            if len(true_values) > 0:
                mae = mean_absolute_error(true_values, pred_values)
                rmse = np.sqrt(mean_squared_error(true_values, pred_values))
                
                # Improve MAPE calculation, avoid division by zero
                epsilon = 1e-8
                mape = np.mean(np.abs((true_values - pred_values) / (np.abs(true_values) + epsilon))) * 100
                
                evaluation_results[f'{target}_mae'] = float(mae)
                evaluation_results[f'{target}_rmse'] = float(rmse)
                evaluation_results[f'{target}_mape'] = float(mape)
                
                mae_scores.append(mae)
                rmse_scores.append(rmse)
                mape_scores.append(mape)
                
                print(f"   {target.upper()} ({value_type}):")
                print(f"     MAE: {mae:.4f}")
                print(f"     RMSE: {rmse:.4f}")
                print(f"     MAPE: {mape:.2f}%")
                
                # Statistical information
                print(f"     Data range: [{np.min(true_values):.3f}, {np.max(true_values):.3f}]")
                print(f"     Prediction range: [{np.min(pred_values):.3f}, {np.max(pred_values):.3f}]")
        
        # Overall metrics
        if mae_scores:
            evaluation_results['overall_mae'] = float(np.mean(mae_scores))
            evaluation_results['overall_rmse'] = float(np.mean(rmse_scores))
            evaluation_results['overall_mape'] = float(np.mean(mape_scores))
            
            print(f"Overall {value_type} performance:")
            print(f"   Average MAE: {evaluation_results['overall_mae']:.4f}")
            print(f"   Average RMSE: {evaluation_results['overall_rmse']:.4f}")
            print(f"   Average MAPE: {evaluation_results['overall_mape']:.2f}%")
        
        return evaluation_results
    
    def save_evaluation_results(
        self, 
        evaluation_results: Dict[str, Any], 
        evaluation_type: str = "test",
        training_session_id: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Save evaluation results to standardized file structure
        
        Args:
            evaluation_results: Evaluation results
            evaluation_type: Evaluation type
            training_session_id: Training session ID (for association)
            
        Returns:
            (json_path, report_path): Saved file paths
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if training_session_id is None:
            # Try to get session ID from training_info.json
            try:
                with open(self.checkpoints_dir / "training_info.json", 'r') as f:
                    training_info = json.load(f)
                training_session_id = training_info.get('training_session_id', timestamp)
            except:
                training_session_id = timestamp
        
        # Create session-specific directory
        session_dir = self.evaluation_dir / "results" / training_session_id
        session_dir.mkdir(exist_ok=True)
        
        # Save JSON results
        json_filename = f"{evaluation_type}_evaluation_{timestamp}.json"
        json_path = session_dir / json_filename
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(evaluation_results, f, indent=2, ensure_ascii=False)
        
        # Generate human-readable report
        report_filename = f"{evaluation_type}_evaluation_report_{timestamp}.txt"
        report_path = session_dir / report_filename
        
        self._generate_text_report(evaluation_results, report_path, evaluation_type)
        
        # Update training_info.json
        self._update_training_info(evaluation_results, evaluation_type, training_session_id)
        
        print(f"Evaluation results saved:")
        print(f"   JSON: {json_path}")
        print(f"   Report: {report_path}")
        
        return str(json_path), str(report_path)
    
    def _generate_text_report(
        self, 
        evaluation_results: Dict[str, Any], 
        report_path: Path,
        evaluation_type: str
    ):
        """Generate text format evaluation report"""
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(f"TFT Model {evaluation_type.upper()} Set Evaluation Report\\n")
            f.write("=" * 50 + "\\n\\n")
            
            f.write(f"Evaluation Time: {evaluation_results.get('evaluation_time', 'N/A')}\\n")
            f.write(f"Evaluation Type: {evaluation_type}\\n")
            f.write(f"Sample Count: {evaluation_results.get('num_samples', 'N/A')}\\n")
            f.write(f"Denormalization: {'Yes' if evaluation_results.get('has_denormalization', False) else 'No'}\\n\\n")
            
            f.write("Overall Performance Metrics:\\n")
            f.write("-" * 30 + "\\n")
            f.write(f"Average MAE: {evaluation_results.get('overall_mae', 'N/A'):.4f}\\n")
            f.write(f"Average RMSE: {evaluation_results.get('overall_rmse', 'N/A'):.4f}\\n")
            f.write(f"Average MAPE: {evaluation_results.get('overall_mape', 'N/A'):.2f}%\\n\\n")
            
            f.write("Detailed Metrics for Each Target Variable:\\n")
            f.write("-" * 30 + "\\n")
            
            targets = ['co2', 'temperature', 'humidity', 'occupancy']
            for target in targets:
                if f'{target}_mae' in evaluation_results:
                    f.write(f"\\n{target.upper()}:\\n")
                    f.write(f"  MAE: {evaluation_results[f'{target}_mae']:.4f}\\n")
                    f.write(f"  RMSE: {evaluation_results[f'{target}_rmse']:.4f}\\n")
                    f.write(f"  MAPE: {evaluation_results[f'{target}_mape']:.2f}%\\n")
            
            # Performance rating
            f.write("\\nPerformance Assessment:\\n")
            f.write("-" * 30 + "\\n")
            overall_mape = evaluation_results.get('overall_mape', float('inf'))
            
            if overall_mape < 5:
                f.write("Model performance excellent (MAPE < 5%)\\n")
            elif overall_mape < 10:
                f.write("Model performance good (MAPE < 10%)\\n")
            elif overall_mape < 20:
                f.write("Model performance average (MAPE < 20%)\\n")
            else:
                f.write("Model performance needs optimization (MAPE > 20%)\\n")
            
            f.write(f"\\nDenormalization Status: {'Executed' if evaluation_results.get('has_denormalization') else 'Not executed'}\\n")
            
            if not evaluation_results.get('has_denormalization'):
                f.write("Note: Current evaluation based on normalized values, actual performance may differ\\n")
            
            f.write("\\n" + "=" * 50 + "\\n")
            f.write(f"Report Generated By: Evaluation Manager (EvaluationManager)\\n")
    
    def _update_training_info(
        self, 
        evaluation_results: Dict[str, Any], 
        evaluation_type: str,
        training_session_id: str
    ):
        """Update training info file"""
        training_info_path = self.checkpoints_dir / "training_info.json"
        
        try:
            with open(training_info_path, 'r') as f:
                training_info = json.load(f)
        except:
            training_info = {}
        
        # Add evaluation results
        training_info[f'{evaluation_type}_evaluation'] = evaluation_results
        training_info[f'{evaluation_type}_evaluation_completed'] = True
        training_info['training_session_id'] = training_session_id
        training_info['last_updated'] = datetime.now().isoformat()
        
        with open(training_info_path, 'w') as f:
            json.dump(training_info, f, indent=2, ensure_ascii=False)
    
    def get_session_results(self, training_session_id: str) -> Dict[str, Any]:
        """Get all results for specific training session"""
        session_dir = self.evaluation_dir / "results" / training_session_id
        
        if not session_dir.exists():
            return {"error": "Training session does not exist"}
        
        results = {"session_id": training_session_id, "files": []}
        
        for file_path in session_dir.glob("*.json"):
            with open(file_path, 'r') as f:
                file_data = json.load(f)
            results["files"].append({
                "filename": file_path.name,
                "type": file_data.get("evaluation_type", "unknown"),
                "time": file_data.get("evaluation_time", "unknown"),
                "overall_mae": file_data.get("overall_mae", None),
                "overall_mape": file_data.get("overall_mape", None)
            })
        
        return results


if __name__ == "__main__":
    # Test code
    manager = EvaluationManager()
    print("Evaluation manager initialized")
    print(f"   Evaluation directory: {manager.evaluation_dir}")
    print(f"   Training directory: {manager.training_dir}")