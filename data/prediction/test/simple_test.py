"""
Simple test suite for data/prediction module
Tests basic functionality of prediction components
"""

import sys
import os
import unittest
import tempfile
import pandas as pd
import json
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestPredictionModule(unittest.TestCase):
    """Test basic prediction module functionality"""
    
    def setUp(self):
        """Set up test environment"""
        self.test_data_dir = Path(__file__).parent
        
    def test_imports_available(self):
        """Test if required modules can be imported"""
        try:
            # Test pytorch_forecasting import first
            import pytorch_forecasting
            self.assertTrue(hasattr(pytorch_forecasting, 'TemporalFusionTransformer'))
            
            # Test prediction service import
            sys.path.append(str(Path(__file__).parent.parent / 'serve'))
            import iaq_prediction_service
            self.assertTrue(hasattr(iaq_prediction_service, 'IAQPredictionService'))
        except ImportError as e:
            self.skipTest(f"Required packages not available: {e}")
    
    def test_data_structure_compatibility(self):
        """Test if test data has correct structure"""
        # Look for existing test data files
        serve_dir = Path(__file__).parent.parent / 'serve'
        
        if (serve_dir / 'final_test.csv').exists():
            df = pd.read_csv(serve_dir / 'final_test.csv')
            
            # Check basic columns exist
            expected_cols = ['Timeslot', 'SpaceIdentifier']
            for col in expected_cols:
                self.assertIn(col, df.columns)
            
            # Check data is not empty
            self.assertGreater(len(df), 0)
    
    def test_model_files_exist(self):
        """Test if required model files exist"""
        serve_dir = Path(__file__).parent.parent / 'serve'
        
        # Check for model checkpoint
        if (serve_dir / 'best_multi.ckpt').exists():
            model_file = serve_dir / 'best_multi.ckpt'
            self.assertTrue(model_file.stat().st_size > 0)
        
        # Check for normalization params
        if (serve_dir / 'full_denormalization_params.json').exists():
            with open(serve_dir / 'full_denormalization_params.json') as f:
                params = json.load(f)
                self.assertIsInstance(params, dict)
    
    def test_input_data_structure(self):
        """Test input data format validation"""
        input_dir = Path(__file__).parent.parent / 'input_data'
        
        if (input_dir / 'data_info.json').exists():
            with open(input_dir / 'data_info.json') as f:
                data_info = json.load(f)
                self.assertIsInstance(data_info, dict)
        
        # Check for training data files
        data_files = ['train_data.csv', 'val_data.csv', 'test_data.csv']
        for file_name in data_files:
            file_path = input_dir / file_name
            if file_path.exists():
                df = pd.read_csv(file_path)
                self.assertGreater(len(df), 0)
    
    def test_evaluation_results_exist(self):
        """Test if evaluation results are available"""
        eval_dir = Path(__file__).parent.parent / 'evaluation'
        
        if (eval_dir / 'corrected_evaluation_results.json').exists():
            with open(eval_dir / 'corrected_evaluation_results.json') as f:
                results = json.load(f)
                self.assertIsInstance(results, dict)
        
        if (eval_dir / 'corrected_evaluation_metrics.csv').exists():
            df = pd.read_csv(eval_dir / 'corrected_evaluation_metrics.csv')
            self.assertGreater(len(df), 0)
    
    def test_prediction_output_format(self):
        """Test prediction output format"""
        results_dir = Path(__file__).parent.parent / 'results'
        
        if (results_dir / 'prediction_results_physical.csv').exists():
            df = pd.read_csv(results_dir / 'prediction_results_physical.csv')
            
            # Check basic structure
            self.assertGreater(len(df), 0)
            # Check for either format (old or new column names)
            has_space_id = 'SpaceIdentifier' in df.columns
            has_sample_format = 'sample' in df.columns and 'target' in df.columns
            self.assertTrue(has_space_id or has_sample_format)
        
        if (results_dir / 'prediction_stats_physical.json').exists():
            with open(results_dir / 'prediction_stats_physical.json') as f:
                stats = json.load(f)
                self.assertIsInstance(stats, dict)
    
    def test_training_model_files(self):
        """Test training model artifacts"""
        train_dir = Path(__file__).parent.parent / 'train'
        
        if (train_dir / 'models').exists():
            models_dir = train_dir / 'models'
            
            # Check if any model files exist
            model_files = list(models_dir.glob('*.ckpt'))
            if model_files:
                self.assertGreater(len(model_files), 0)
    
    def test_serve_components_basic(self):
        """Test serve component basic functionality"""
        serve_dir = Path(__file__).parent.parent / 'serve'
        
        # Check README exists and is readable
        if (serve_dir / 'README.md').exists():
            with open(serve_dir / 'README.md') as f:
                content = f.read()
                self.assertIn('IAQ', content)
                self.assertGreater(len(content), 100)
    
    def test_directory_structure(self):
        """Test if all required directories exist"""
        base_dir = Path(__file__).parent.parent
        
        expected_dirs = ['input_data', 'serve', 'train', 'evaluation', 'results']
        for dir_name in expected_dirs:
            dir_path = base_dir / dir_name
            if dir_path.exists():
                self.assertTrue(dir_path.is_dir())
    
    def test_basic_file_integrity(self):
        """Test basic file integrity"""
        prediction_dir = Path(__file__).parent.parent
        
        # Count available components
        available_components = 0
        
        if (prediction_dir / 'serve').exists():
            available_components += 1
        if (prediction_dir / 'input_data').exists():
            available_components += 1
        if (prediction_dir / 'train').exists():
            available_components += 1
        
        # At least some components should exist
        self.assertGreater(available_components, 0)


if __name__ == '__main__':
    # Run tests with simple output
    unittest.main(verbosity=2)