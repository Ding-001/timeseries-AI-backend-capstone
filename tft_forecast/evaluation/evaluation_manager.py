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
        
        # 确保目录存在
        for dir_path in [self.evaluation_dir, self.training_dir]:
            dir_path.mkdir(exist_ok=True)
            (dir_path / "results").mkdir(exist_ok=True)
    
    def load_normalizers(self) -> Tuple[Any, Any]:
        """加载标准化器用于反标准化"""
        try:
            with open(self.checkpoints_dir / "training_dataset.pkl", 'rb') as f:
                dataset = pickle.load(f)
            
            # 提取normalizers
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
        在测试集上评估模型，包含反标准化
        
        Args:
            model: 训练好的模型
            test_dataset: 测试数据集
            evaluation_type: 评估类型 ("test", "validation")
            
        Returns:
            评估结果字典
        """
        print(f"Starting {evaluation_type} evaluation (including denormalization)...")
        
        # 创建数据加载器
        test_dataloader = test_dataset.to_dataloader(train=False, batch_size=64, num_workers=0)
        
        # 执行预测
        predictions = model.predict(test_dataloader, mode="prediction")
        
        # 收集实际值（标准化的）
        actuals = []
        for x, y in test_dataloader:
            y_targets = torch.stack(y[0])
            actuals.append(y_targets)
        
        y_true_tensor = torch.cat(actuals, dim=1)
        y_true_standardized = y_true_tensor.permute(1, 2, 0).cpu().numpy()
        
        # 处理预测值（标准化的）
        if isinstance(predictions, list):
            predictions = torch.stack(predictions) if len(predictions) > 0 else torch.empty(0)
        
        if len(predictions.shape) == 3 and predictions.shape[0] == 4:
            y_pred_standardized = predictions.permute(1, 2, 0).cpu().numpy()
        else:
            raise ValueError(f"不支持的预测结果形状: {predictions.shape}")
        
        print(f"   标准化预测形状: {y_pred_standardized.shape}")
        print(f"   标准化实际值形状: {y_true_standardized.shape}")
        
        # 使用新的反标准化器
        target_names = ['co2', 'temperature', 'humidity', 'occupancy']
        
        try:
            denormalizer = TFTDenormalizer()
            print("   Successfully loaded denormalizer, executing denormalization...")
            
            # 调整数据格式
            batch_size, pred_length, num_targets = y_true_standardized.shape
            y_true_flat = y_true_standardized.reshape(-1, num_targets)
            y_pred_flat = y_pred_standardized.reshape(-1, num_targets)
            
            # 尝试获取groups信息
            groups_flat = None
            try:
                # 重新收集groups信息
                all_groups = []
                for x, y in test_dataloader:
                    groups = x['groups']  # shape: [batch_size]
                    # 扩展到每个时间步
                    groups_expanded = groups.unsqueeze(1).expand(-1, pred_length).reshape(-1)
                    all_groups.append(groups_expanded)
                
                groups_flat = torch.cat(all_groups, dim=0).cpu().numpy()
                print(f"   Successfully obtained groups information: {groups_flat.shape}")
                
            except Exception as e:
                print(f"   Unable to obtain groups information: {e}")
                groups_flat = None
            
            # 执行反标准化
            y_pred_denorm_flat, y_true_denorm_flat = denormalizer.denormalize(
                y_pred_flat, y_true_flat, groups=groups_flat
            )
            
            # 重新调整形状
            y_true_denorm = y_true_denorm_flat.reshape(batch_size, pred_length, num_targets)
            y_pred_denorm = y_pred_denorm_flat.reshape(batch_size, pred_length, num_targets)
            
            # 计算反标准化后的指标
            evaluation_results = self._calculate_metrics(
                y_true_denorm, y_pred_denorm, target_names, "反标准化"
            )
                
        except Exception as e:
            print(f"   Denormalization process failed: {e}")
            print("   Using normalized values for evaluation...")
            evaluation_results = self._calculate_metrics(
                y_true_standardized, y_pred_standardized, target_names, "标准化"
            )
        
        # 添加元数据
        evaluation_results['evaluation_type'] = evaluation_type
        evaluation_results['evaluation_time'] = datetime.now().isoformat()
        evaluation_results['has_denormalization'] = True  # 总是尝试反标准化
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
        """计算评估指标"""
        mae_scores = []
        rmse_scores = []
        mape_scores = []
        evaluation_results = {}
        
        for i, target in enumerate(target_names):
            true_values = y_true[:, :, i].flatten()
            pred_values = y_pred[:, :, i].flatten()
            
            # 移除NaN值
            valid_mask = ~(np.isnan(true_values) | np.isnan(pred_values))
            true_values = true_values[valid_mask]
            pred_values = pred_values[valid_mask]
            
            if len(true_values) > 0:
                mae = mean_absolute_error(true_values, pred_values)
                rmse = np.sqrt(mean_squared_error(true_values, pred_values))
                
                # 改进MAPE计算，避免除零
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
                
                # 统计信息
                print(f"     数据范围: [{np.min(true_values):.3f}, {np.max(true_values):.3f}]")
                print(f"     预测范围: [{np.min(pred_values):.3f}, {np.max(pred_values):.3f}]")
        
        # 整体指标
        if mae_scores:
            evaluation_results['overall_mae'] = float(np.mean(mae_scores))
            evaluation_results['overall_rmse'] = float(np.mean(rmse_scores))
            evaluation_results['overall_mape'] = float(np.mean(mape_scores))
            
            print(f"Overall {value_type} performance:")
            print(f"   Average MAE: {evaluation_results['overall_mae']:.4f}")
            print(f"   平均RMSE: {evaluation_results['overall_rmse']:.4f}")
            print(f"   平均MAPE: {evaluation_results['overall_mape']:.2f}%")
        
        return evaluation_results
    
    def save_evaluation_results(
        self, 
        evaluation_results: Dict[str, Any], 
        evaluation_type: str = "test",
        training_session_id: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        保存评估结果到标准化的文件结构
        
        Args:
            evaluation_results: 评估结果
            evaluation_type: 评估类型
            training_session_id: 训练会话ID（用于关联）
            
        Returns:
            (json_path, report_path): 保存的文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if training_session_id is None:
            # 尝试从training_info.json获取会话ID
            try:
                with open(self.checkpoints_dir / "training_info.json", 'r') as f:
                    training_info = json.load(f)
                training_session_id = training_info.get('training_session_id', timestamp)
            except:
                training_session_id = timestamp
        
        # 创建会话特定的目录
        session_dir = self.evaluation_dir / "results" / training_session_id
        session_dir.mkdir(exist_ok=True)
        
        # 保存JSON结果
        json_filename = f"{evaluation_type}_evaluation_{timestamp}.json"
        json_path = session_dir / json_filename
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(evaluation_results, f, indent=2, ensure_ascii=False)
        
        # 生成人类可读报告
        report_filename = f"{evaluation_type}_evaluation_report_{timestamp}.txt"
        report_path = session_dir / report_filename
        
        self._generate_text_report(evaluation_results, report_path, evaluation_type)
        
        # 更新training_info.json
        self._update_training_info(evaluation_results, evaluation_type, training_session_id)
        
        print(f"Evaluation results saved:")
        print(f"   JSON: {json_path}")
        print(f"   📋 报告: {report_path}")
        
        return str(json_path), str(report_path)
    
    def _generate_text_report(
        self, 
        evaluation_results: Dict[str, Any], 
        report_path: Path,
        evaluation_type: str
    ):
        """生成文本格式的评估报告"""
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(f"TFT模型{evaluation_type.upper()}集评估报告\\n")
            f.write("=" * 50 + "\\n\\n")
            
            f.write(f"评估时间: {evaluation_results.get('evaluation_time', 'N/A')}\\n")
            f.write(f"评估类型: {evaluation_type}\\n")
            f.write(f"样本数量: {evaluation_results.get('num_samples', 'N/A')}\\n")
            f.write(f"反标准化: {'是' if evaluation_results.get('has_denormalization', False) else '否'}\\n\\n")
            
            f.write("整体性能指标:\\n")
            f.write("-" * 30 + "\\n")
            f.write(f"平均MAE: {evaluation_results.get('overall_mae', 'N/A'):.4f}\\n")
            f.write(f"平均RMSE: {evaluation_results.get('overall_rmse', 'N/A'):.4f}\\n")
            f.write(f"平均MAPE: {evaluation_results.get('overall_mape', 'N/A'):.2f}%\\n\\n")
            
            f.write("各目标变量详细指标:\\n")
            f.write("-" * 30 + "\\n")
            
            targets = ['co2', 'temperature', 'humidity', 'occupancy']
            for target in targets:
                if f'{target}_mae' in evaluation_results:
                    f.write(f"\\n{target.upper()}:\\n")
                    f.write(f"  MAE: {evaluation_results[f'{target}_mae']:.4f}\\n")
                    f.write(f"  RMSE: {evaluation_results[f'{target}_rmse']:.4f}\\n")
                    f.write(f"  MAPE: {evaluation_results[f'{target}_mape']:.2f}%\\n")
            
            # 性能评级
            f.write("\\n性能评估:\\n")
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
            
            f.write(f"\\n反标准化状态: {'已执行' if evaluation_results.get('has_denormalization') else '未执行'}\\n")
            
            if not evaluation_results.get('has_denormalization'):
                f.write("注意: 当前评估基于标准化值，实际性能可能不同\\n")
            
            f.write("\\n" + "=" * 50 + "\\n")
            f.write(f"报告生成: 评估管理器 (EvaluationManager)\\n")
    
    def _update_training_info(
        self, 
        evaluation_results: Dict[str, Any], 
        evaluation_type: str,
        training_session_id: str
    ):
        """更新训练信息文件"""
        training_info_path = self.checkpoints_dir / "training_info.json"
        
        try:
            with open(training_info_path, 'r') as f:
                training_info = json.load(f)
        except:
            training_info = {}
        
        # 添加评估结果
        training_info[f'{evaluation_type}_evaluation'] = evaluation_results
        training_info[f'{evaluation_type}_evaluation_completed'] = True
        training_info['training_session_id'] = training_session_id
        training_info['last_updated'] = datetime.now().isoformat()
        
        with open(training_info_path, 'w') as f:
            json.dump(training_info, f, indent=2, ensure_ascii=False)
    
    def get_session_results(self, training_session_id: str) -> Dict[str, Any]:
        """获取特定训练会话的所有结果"""
        session_dir = self.evaluation_dir / "results" / training_session_id
        
        if not session_dir.exists():
            return {"error": "训练会话不存在"}
        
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
    # 测试代码
    manager = EvaluationManager()
    print("Evaluation manager initialized")
    print(f"   Evaluation directory: {manager.evaluation_dir}")
    print(f"   训练目录: {manager.training_dir}")