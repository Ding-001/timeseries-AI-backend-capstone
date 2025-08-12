"""
Complete prediction pipeline
Integrates predictor and quality checker, provides end-to-end prediction service
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json
import os

from .predictor import TFTPredictor
from .quality_checker import PredictionQualityChecker, QualityCheckResult, BusinessRules
from .db_writer import PredictionDBWriter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PredictionPipeline:
    """Complete prediction pipeline"""
    
    def __init__(self, 
                 model_path: str = "checkpoints/best_model.ckpt",
                 db_config: Optional[Dict] = None,
                 business_rules: Optional[BusinessRules] = None,
                 quality_threshold: float = 70.0):
        """
        Initialize prediction pipeline
        
        Args:
            model_path: model file path
            db_config: database configuration
            business_rules: business rules configuration
            quality_threshold: minimum confidence score for quality check pass
        """
        self.model_path = model_path
        self.quality_threshold = quality_threshold
        self.logger = logger
        
        # Initialize components
        try:
            self.predictor = TFTPredictor(model_path)
            self.quality_checker = PredictionQualityChecker(business_rules)
            self.db_writer = PredictionDBWriter() if db_config else None
            self.logger.info("Prediction pipeline initialized successfully")
        except Exception as e:
            self.logger.error(f"Prediction pipeline initialization failed: {str(e)}")
            raise
    
    def run_prediction_with_quality_check(self, 
                                        start_date: Optional[str] = None,
                                        end_date: Optional[str] = None,
                                        save_to_db: bool = True,
                                        save_to_file: bool = True) -> Dict:
        """
        Run complete prediction workflow with quality check
        
        Args:
            start_date: 预测开始日期 (YYYY-MM-DD)
            end_date: 预测结束日期 (YYYY-MM-DD)
            save_to_db: 是否保存到数据库
            save_to_file: 是否保存到文件
            
        Returns:
            Dict: 包含预测结果和质量检查结果的字典
        """
        pipeline_result = {
            'timestamp': datetime.now(),
            'prediction_successful': False,
            'quality_check_passed': False,
            'predictions': None,
            'quality_result': None,
            'errors': [],
            'warnings': []
        }
        
        try:
            self.logger.info("Starting prediction pipeline execution...")
            
            # 第1步：执行预测
            self.logger.info("Step 1: Execute prediction")
            prediction_result = self.predictor.predict(start_date, end_date)
            
            if not prediction_result['success']:
                pipeline_result['errors'].append(f"预测执行失败: {prediction_result.get('error', '未知错误')}")
                return pipeline_result
            
            predictions_df = prediction_result['predictions']
            pipeline_result['prediction_successful'] = True
            pipeline_result['predictions'] = predictions_df
            
            self.logger.info(f"Prediction completed, generated {len(predictions_df)} prediction records")
            
            # 第2步：获取历史数据用于质量检查
            self.logger.info("Step 2: Prepare quality check data")
            historical_data = self._get_historical_data_for_quality_check()
            
            # 第3步：执行质量检查
            self.logger.info("Step 3: Execute quality check")
            quality_result = self.quality_checker.check_prediction_quality(
                predictions_df, historical_data
            )
            pipeline_result['quality_result'] = quality_result
            
            # 判断质量检查是否通过
            quality_passed = (quality_result.passed and 
                            quality_result.confidence_score >= self.quality_threshold)
            pipeline_result['quality_check_passed'] = quality_passed
            
            self.logger.info(f"质量检查完成，可信度评分: {quality_result.confidence_score:.1f}")
            
            # 第4步：根据质量检查结果决定后续操作
            if quality_passed:
                self.logger.info("质量检查通过，继续保存预测结果")
                
                # 保存到数据库
                if save_to_db and self.db_writer:
                    try:
                        db_result = self.db_writer.save_predictions(predictions_df)
                        if db_result['success']:
                            self.logger.info(f"成功保存{db_result['saved_count']}条记录到数据库")
                        else:
                            pipeline_result['warnings'].append(f"数据库保存失败: {db_result.get('error', '未知错误')}")
                    except Exception as e:
                        pipeline_result['warnings'].append(f"数据库保存异常: {str(e)}")
                
                # 保存到文件
                if save_to_file:
                    self._save_results_to_file(predictions_df, quality_result)
                
            else:
                # 质量检查未通过，记录问题但仍可选择性保存
                self.logger.warning("质量检查未通过，预测结果可信度不足")
                pipeline_result['warnings'].append("预测质量检查未通过")
                
                # 将质量问题添加到警告中
                pipeline_result['warnings'].extend(quality_result.warnings)
                pipeline_result['warnings'].extend(quality_result.business_rule_violations)
                
                # 可选择性保存结果（标记为低质量）
                if save_to_file:
                    self._save_results_to_file(predictions_df, quality_result, quality_flag='low_quality')
            
            # 第5步：生成质量报告
            quality_report = self.quality_checker.generate_quality_report(quality_result)
            self._save_quality_report(quality_report)
            
            self.logger.info("预测管道执行完成")
            
        except Exception as e:
            error_msg = f"预测管道执行过程中出现异常: {str(e)}"
            self.logger.error(error_msg)
            pipeline_result['errors'].append(error_msg)
        
        return pipeline_result
    
    def _get_historical_data_for_quality_check(self) -> Optional[pd.DataFrame]:
        """获取历史数据用于质量检查"""
        try:
            if self.db_writer:
                # 从数据库获取最近14天的历史数据
                end_date = datetime.now()
                start_date = end_date - timedelta(days=14)
                
                query = """
                SELECT timestamp, room_id, co2, temperature, humidity, occupancy
                FROM iaq_wide_v2 
                WHERE timestamp >= %s AND timestamp <= %s
                ORDER BY timestamp DESC
                LIMIT 1000
                """
                
                historical_data = self.db_writer.fetch_data(query, (start_date, end_date))
                if historical_data is not None and len(historical_data) > 0:
                    return historical_data
            
            return None
            
        except Exception as e:
            self.logger.warning(f"获取历史数据失败: {str(e)}")
            return None
    
    def _save_results_to_file(self, 
                             predictions: pd.DataFrame, 
                             quality_result: QualityCheckResult,
                             quality_flag: str = 'passed') -> None:
        """保存预测结果到文件"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # 创建输出目录
            output_dir = "prediction_results"
            os.makedirs(output_dir, exist_ok=True)
            
            # 保存预测数据
            predictions_file = f"{output_dir}/predictions_{timestamp}_{quality_flag}.csv"
            predictions.to_csv(predictions_file, index=False)
            
            # 保存质量检查结果
            quality_file = f"{output_dir}/quality_result_{timestamp}_{quality_flag}.json"
            quality_data = {
                'timestamp': timestamp,
                'quality_flag': quality_flag,
                'passed': quality_result.passed,
                'confidence_score': quality_result.confidence_score,
                'warnings': quality_result.warnings,
                'errors': quality_result.errors,
                'business_rule_violations': quality_result.business_rule_violations,
                'quality_metrics': quality_result.quality_metrics
            }
            
            with open(quality_file, 'w', encoding='utf-8') as f:
                json.dump(quality_data, f, ensure_ascii=False, indent=2, default=str)
            
            self.logger.info(f"预测结果已保存到: {predictions_file}")
            self.logger.info(f"质量检查结果已保存到: {quality_file}")
            
        except Exception as e:
            self.logger.error(f"保存结果到文件失败: {str(e)}")
    
    def _save_quality_report(self, quality_report: str) -> None:
        """保存质量报告"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # 创建报告目录
            report_dir = "quality_reports"
            os.makedirs(report_dir, exist_ok=True)
            
            report_file = f"{report_dir}/quality_report_{timestamp}.txt"
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(quality_report)
            
            self.logger.info(f"质量报告已保存到: {report_file}")
            
        except Exception as e:
            self.logger.error(f"保存质量报告失败: {str(e)}")
    
    def run_batch_prediction_with_monitoring(self, 
                                           batch_configs: List[Dict],
                                           parallel: bool = False) -> List[Dict]:
        """
        批量运行预测任务并监控质量
        
        Args:
            batch_configs: 批量配置列表，每个配置包含start_date, end_date等参数
            parallel: 是否并行执行（当前版本串行执行）
            
        Returns:
            List[Dict]: 每个批次的执行结果
        """
        batch_results = []
        
        for i, config in enumerate(batch_configs):
            self.logger.info(f"执行批次 {i+1}/{len(batch_configs)}")
            
            try:
                result = self.run_prediction_with_quality_check(**config)
                result['batch_index'] = i
                result['batch_config'] = config
                batch_results.append(result)
                
                # 记录批次结果摘要
                if result['prediction_successful']:
                    quality_score = result.get('quality_result', {}).get('confidence_score', 0)
                    self.logger.info(f"批次 {i+1} 完成 - 质量评分: {quality_score:.1f}")
                else:
                    self.logger.error(f"批次 {i+1} 失败")
                
            except Exception as e:
                error_result = {
                    'batch_index': i,
                    'batch_config': config,
                    'prediction_successful': False,
                    'quality_check_passed': False,
                    'errors': [f"批次执行异常: {str(e)}"],
                    'warnings': []
                }
                batch_results.append(error_result)
                self.logger.error(f"批次 {i+1} 异常: {str(e)}")
        
        # 生成批量执行摘要
        self._generate_batch_summary(batch_results)
        
        return batch_results
    
    def _generate_batch_summary(self, batch_results: List[Dict]) -> None:
        """生成批量执行摘要报告"""
        try:
            total_batches = len(batch_results)
            successful_predictions = sum(1 for r in batch_results if r['prediction_successful'])
            passed_quality_checks = sum(1 for r in batch_results if r['quality_check_passed'])
            
            summary = []
            summary.append("="*60)
            summary.append("批量预测执行摘要")
            summary.append("="*60)
            summary.append(f"总批次数: {total_batches}")
            summary.append(f"预测成功: {successful_predictions}/{total_batches} ({successful_predictions/total_batches*100:.1f}%)")
            summary.append(f"质量检查通过: {passed_quality_checks}/{total_batches} ({passed_quality_checks/total_batches*100:.1f}%)")
            summary.append("")
            
            # 质量评分分布
            quality_scores = [r.get('quality_result', {}).get('confidence_score', 0) 
                            for r in batch_results if r.get('quality_result')]
            if quality_scores:
                summary.append("质量评分统计:")
                summary.append(f"  平均分: {np.mean(quality_scores):.1f}")
                summary.append(f"  最高分: {np.max(quality_scores):.1f}")
                summary.append(f"  最低分: {np.min(quality_scores):.1f}")
                summary.append("")
            
            # 常见问题统计
            all_warnings = []
            all_errors = []
            for result in batch_results:
                all_warnings.extend(result.get('warnings', []))
                all_errors.extend(result.get('errors', []))
            
            if all_errors:
                summary.append("常见错误:")
                error_counts = {}
                for error in all_errors:
                    error_counts[error] = error_counts.get(error, 0) + 1
                for error, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                    summary.append(f"  {error} (出现{count}次)")
                summary.append("")
            
            summary.append("="*60)
            
            # 保存摘要
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            summary_dir = "batch_summaries"
            os.makedirs(summary_dir, exist_ok=True)
            
            summary_file = f"{summary_dir}/batch_summary_{timestamp}.txt"
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write("\n".join(summary))
            
            self.logger.info(f"批量执行摘要已保存到: {summary_file}")
            
        except Exception as e:
            self.logger.error(f"生成批量摘要失败: {str(e)}")

# 使用示例和测试
if __name__ == "__main__":
    # 数据库配置
    db_config = {
        'host': 'localhost',
        'database': 'sensor_data',
        'user': 'jeffery',
        'password': 'password'
    }
    
    # 创建自定义业务规则
    custom_rules = BusinessRules(
        co2_range=(300, 1500),
        temperature_range=(16, 32),
        comfort_co2_threshold=800
    )
    
    # 创建预测管道
    pipeline = PredictionPipeline(
        model_path="checkpoints/best_model.ckpt",
        db_config=db_config,
        business_rules=custom_rules,
        quality_threshold=75.0
    )
    
    # 运行单次预测
    result = pipeline.run_prediction_with_quality_check(
        start_date="2025-07-20",
        end_date="2025-07-27",
        save_to_db=True,
        save_to_file=True
    )
    
    print(f"Prediction execution: {'successful' if result['prediction_successful'] else 'failed'}")
    print(f"Quality check: {'passed' if result['quality_check_passed'] else 'failed'}")
    if result['quality_result']:
        print(f"Confidence score: {result['quality_result'].confidence_score:.1f}")