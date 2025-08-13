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
            start_date: Prediction start date (YYYY-MM-DD)
            end_date: Prediction end date (YYYY-MM-DD)
            save_to_db: Whether to save to database
            save_to_file: Whether to save to file
            
        Returns:
            Dict: Dictionary containing prediction results and quality check results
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
            
            # Step 1: Execute prediction
            self.logger.info("Step 1: Execute prediction")
            prediction_result = self.predictor.predict(start_date, end_date)
            
            if not prediction_result['success']:
                pipeline_result['errors'].append(f"Prediction execution failed: {prediction_result.get('error', 'Unknown error')}")
                return pipeline_result
            
            predictions_df = prediction_result['predictions']
            pipeline_result['prediction_successful'] = True
            pipeline_result['predictions'] = predictions_df
            
            self.logger.info(f"Prediction completed, generated {len(predictions_df)} prediction records")
            
            # Step 2: Get historical data for quality check
            self.logger.info("Step 2: Prepare quality check data")
            historical_data = self._get_historical_data_for_quality_check()
            
            # Step 3: Execute quality check
            self.logger.info("Step 3: Execute quality check")
            quality_result = self.quality_checker.check_prediction_quality(
                predictions_df, historical_data
            )
            pipeline_result['quality_result'] = quality_result
            
            # Determine if quality check passed
            quality_passed = (quality_result.passed and 
                            quality_result.confidence_score >= self.quality_threshold)
            pipeline_result['quality_check_passed'] = quality_passed
            
            self.logger.info(f"Quality check completed, confidence score: {quality_result.confidence_score:.1f}")
            
            # Step 4: Decide subsequent operations based on quality check results
            if quality_passed:
                self.logger.info("Quality check passed, continuing to save prediction results")
                
                # Save to database
                if save_to_db and self.db_writer:
                    try:
                        db_result = self.db_writer.save_predictions(predictions_df)
                        if db_result['success']:
                            self.logger.info(f"Successfully saved {db_result['saved_count']} records to database")
                        else:
                            pipeline_result['warnings'].append(f"Database save failed: {db_result.get('error', 'Unknown error')}")
                    except Exception as e:
                        pipeline_result['warnings'].append(f"Database save exception: {str(e)}")
                
                # Save to file
                if save_to_file:
                    self._save_results_to_file(predictions_df, quality_result)
                
            else:
                # Quality check failed, record issues but still save optionally
                self.logger.warning("Quality check failed, prediction results have insufficient confidence")
                pipeline_result['warnings'].append("Prediction quality check failed")
                
                # Add quality issues to warnings
                pipeline_result['warnings'].extend(quality_result.warnings)
                pipeline_result['warnings'].extend(quality_result.business_rule_violations)
                
                # Optionally save results (marked as low quality)
                if save_to_file:
                    self._save_results_to_file(predictions_df, quality_result, quality_flag='low_quality')
            
            # Step 5: Generate quality report
            quality_report = self.quality_checker.generate_quality_report(quality_result)
            self._save_quality_report(quality_report)
            
            self.logger.info("Prediction pipeline execution completed")
            
        except Exception as e:
            error_msg = f"Exception occurred during prediction pipeline execution: {str(e)}"
            self.logger.error(error_msg)
            pipeline_result['errors'].append(error_msg)
        
        return pipeline_result
    
    def _get_historical_data_for_quality_check(self) -> Optional[pd.DataFrame]:
        """Get historical data for quality check"""
        try:
            if self.db_writer:
                # Get historical data from last 14 days from database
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
            self.logger.warning(f"Failed to get historical data: {str(e)}")
            return None
    
    def _save_results_to_file(self, 
                             predictions: pd.DataFrame, 
                             quality_result: QualityCheckResult,
                             quality_flag: str = 'passed') -> None:
        """Save prediction results to file"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Create output directory
            output_dir = "prediction_results"
            os.makedirs(output_dir, exist_ok=True)
            
            # Save prediction data
            predictions_file = f"{output_dir}/predictions_{timestamp}_{quality_flag}.csv"
            predictions.to_csv(predictions_file, index=False)
            
            # Save quality check results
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
            
            self.logger.info(f"Prediction results saved to: {predictions_file}")
            self.logger.info(f"Quality check results saved to: {quality_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save results to file: {str(e)}")
    
    def _save_quality_report(self, quality_report: str) -> None:
        """Save quality report"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Create report directory
            report_dir = "quality_reports"
            os.makedirs(report_dir, exist_ok=True)
            
            report_file = f"{report_dir}/quality_report_{timestamp}.txt"
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(quality_report)
            
            self.logger.info(f"Quality report saved to: {report_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save quality report: {str(e)}")
    
    def run_batch_prediction_with_monitoring(self, 
                                           batch_configs: List[Dict],
                                           parallel: bool = False) -> List[Dict]:
        """
        Run batch prediction tasks with quality monitoring
        
        Args:
            batch_configs: Batch configuration list, each config contains start_date, end_date and other parameters
            parallel: Whether to execute in parallel (current version executes serially)
            
        Returns:
            List[Dict]: Execution results for each batch
        """
        batch_results = []
        
        for i, config in enumerate(batch_configs):
            self.logger.info(f"Executing batch {i+1}/{len(batch_configs)}")
            
            try:
                result = self.run_prediction_with_quality_check(**config)
                result['batch_index'] = i
                result['batch_config'] = config
                batch_results.append(result)
                
                # Record batch result summary
                if result['prediction_successful']:
                    quality_score = result.get('quality_result', {}).get('confidence_score', 0)
                    self.logger.info(f"Batch {i+1} completed - quality score: {quality_score:.1f}")
                else:
                    self.logger.error(f"Batch {i+1} failed")
                
            except Exception as e:
                error_result = {
                    'batch_index': i,
                    'batch_config': config,
                    'prediction_successful': False,
                    'quality_check_passed': False,
                    'errors': [f"Batch execution exception: {str(e)}"],
                    'warnings': []
                }
                batch_results.append(error_result)
                self.logger.error(f"Batch {i+1} exception: {str(e)}")
        
        # Generate batch execution summary
        self._generate_batch_summary(batch_results)
        
        return batch_results
    
    def _generate_batch_summary(self, batch_results: List[Dict]) -> None:
        """Generate batch execution summary report"""
        try:
            total_batches = len(batch_results)
            successful_predictions = sum(1 for r in batch_results if r['prediction_successful'])
            passed_quality_checks = sum(1 for r in batch_results if r['quality_check_passed'])
            
            summary = []
            summary.append("="*60)
            summary.append("Batch Prediction Execution Summary")
            summary.append("="*60)
            summary.append(f"Total batches: {total_batches}")
            summary.append(f"Prediction success: {successful_predictions}/{total_batches} ({successful_predictions/total_batches*100:.1f}%)")
            summary.append(f"Quality check passed: {passed_quality_checks}/{total_batches} ({passed_quality_checks/total_batches*100:.1f}%)")
            summary.append("")
            
            # Quality score distribution
            quality_scores = [r.get('quality_result', {}).get('confidence_score', 0) 
                            for r in batch_results if r.get('quality_result')]
            if quality_scores:
                summary.append("Quality score statistics:")
                summary.append(f"  Average: {np.mean(quality_scores):.1f}")
                summary.append(f"  Maximum: {np.max(quality_scores):.1f}")
                summary.append(f"  Minimum: {np.min(quality_scores):.1f}")
                summary.append("")
            
            # Common issues statistics
            all_warnings = []
            all_errors = []
            for result in batch_results:
                all_warnings.extend(result.get('warnings', []))
                all_errors.extend(result.get('errors', []))
            
            if all_errors:
                summary.append("Common errors:")
                error_counts = {}
                for error in all_errors:
                    error_counts[error] = error_counts.get(error, 0) + 1
                for error, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                    summary.append(f"  {error} (occurred {count} times)")
                summary.append("")
            
            summary.append("="*60)
            
            # Save summary
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            summary_dir = "batch_summaries"
            os.makedirs(summary_dir, exist_ok=True)
            
            summary_file = f"{summary_dir}/batch_summary_{timestamp}.txt"
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write("\n".join(summary))
            
            self.logger.info(f"Batch execution summary saved to: {summary_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to generate batch summary: {str(e)}")

# Usage examples and testing
if __name__ == "__main__":
    # Database configuration
    db_config = {
        'host': 'localhost',
        'database': 'sensor_data',
        'user': 'jeffery',
        'password': 'password'
    }
    
    # Create custom business rules
    custom_rules = BusinessRules(
        co2_range=(300, 1500),
        temperature_range=(16, 32),
        comfort_co2_threshold=800
    )
    
    # Create prediction pipeline
    pipeline = PredictionPipeline(
        model_path="checkpoints/best_model.ckpt",
        db_config=db_config,
        business_rules=custom_rules,
        quality_threshold=75.0
    )
    
    # Run single prediction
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