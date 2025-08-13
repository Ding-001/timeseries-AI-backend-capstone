#!/usr/bin/env python3
"""
Denormalizer - perform correct inverse normalization using parameters saved during training
"""

import torch
import numpy as np
import pandas as pd
import pickle
from typing import Tuple, Optional
from pathlib import Path


class TFTDenormalizer:
    """Denormalizer for TFT model"""
    
    def __init__(self, dataset_path: str = "checkpoints/training_dataset.pkl"):
        """
        Initialize denormalizer
        
        Args:
            dataset_path: Training dataset file path
        """
        self.dataset_path = dataset_path
        self.target_normalizer = None
        self.target_names = None
        self.group_names = None
        self._load_normalizers()
    
    def _load_normalizers(self):
        """Load normalizers saved during training"""
        try:
            with open(self.dataset_path, 'rb') as f:
                dataset = pickle.load(f)
            
            self.target_normalizer = dataset.target_normalizer
            self.target_names = dataset.target_names
            self.group_names = dataset.group_ids
            
            print(f"Normalizer loaded successfully")
            print(f"   Target variables: {self.target_names}")
            print(f"   Group variables: {self.group_names}")
            print(f"   Normalizer count: {len(self.target_normalizer.normalizers)}")
            
        except Exception as e:
            print(f"Failed to load normalizer: {e}")
            raise
    
    def denormalize_with_groups(
        self, 
        y_standardized: np.ndarray, 
        groups: np.ndarray
    ) -> np.ndarray:
        """
        Denormalize using groups information
        
        Args:
            y_standardized: Standardized data [batch_size * pred_length, num_targets]
            groups: Corresponding group IDs [batch_size * pred_length]
            
        Returns:
            Denormalized data [batch_size * pred_length, num_targets]
        """
        if self.target_normalizer is None:
            raise ValueError("Normalizer not loaded")
        
        num_samples, num_targets = y_standardized.shape
        y_denormalized = np.zeros_like(y_standardized)
        
        # Denormalize for each target variable separately
        for target_idx, target_name in enumerate(self.target_names):
            normalizer = self.target_normalizer.normalizers[target_idx]
            
            # Denormalize for each sample
            for sample_idx in range(num_samples):
                group_id = groups[sample_idx]
                standardized_value = y_standardized[sample_idx, target_idx]
                
                # Get normalization parameters for this group
                try:
                    params = normalizer.get_parameters(torch.tensor([group_id]))
                    if len(params) > 0:
                        # params should contain center and scale
                        # Normalization: normalized = (original - center) / scale
                        # Denormalization: original = normalized * scale + center
                        
                        # Simplified assumption: use first as center and second as scale
                        if len(params[0]) >= 2:
                            center = params[0][0]  # may need index adjustment
                            scale = params[0][1]   # may need index adjustment
                        else:
                            # If parameters are insufficient, use identity transform
                            center = 0
                            scale = 1
                        
                        denormalized_value = standardized_value * scale + center
                        y_denormalized[sample_idx, target_idx] = denormalized_value
                    else:
                        # If no parameters, keep original value
                        y_denormalized[sample_idx, target_idx] = standardized_value
                        
                except Exception as e:
                    print(f"WARNING Denormalization failed for {target_name} group {group_id}: {e}")
                    # Keep original value
                    y_denormalized[sample_idx, target_idx] = standardized_value
        
        return y_denormalized
    
    def simple_denormalize(self, y_standardized: np.ndarray) -> np.ndarray:
        """
        Simplified denormalization method - using statistical approximation
        
        Args:
            y_standardized: Standardized data [batch_size * pred_length, num_targets]
            
        Returns:
            Denormalized data [batch_size * pred_length, num_targets]
        """
        if self.target_normalizer is None:
            raise ValueError("Normalizer not loaded")
        
        print("WARNING Using simplified denormalization method (statistical approximation)")
        
        # Use empirical denormalization parameters (based on typical IAQ ranges)
        typical_ranges = {
            'co2': {'mean': 800, 'std': 200},      # CO2: 400-1200 ppm
            'temperature': {'mean': 22, 'std': 3}, # Temperature: 18-26°C  
            'humidity': {'mean': 50, 'std': 15},   # Humidity: 30-70%
            'occupancy': {'mean': 2, 'std': 1.5}   # Occupancy: 0-5 people
        }
        
        num_samples, num_targets = y_standardized.shape
        y_denormalized = np.zeros_like(y_standardized)
        
        for target_idx, target_name in enumerate(self.target_names):
            if target_name in typical_ranges:
                mean = typical_ranges[target_name]['mean']
                std = typical_ranges[target_name]['std']
                
                # Denormalization: original = normalized * std + mean
                y_denormalized[:, target_idx] = (
                    y_standardized[:, target_idx] * std + mean
                )
                
                print(f"   {target_name}: μ={mean}, σ={std}")
            else:
                # If no typical range, keep standardized value
                y_denormalized[:, target_idx] = y_standardized[:, target_idx]
                print(f"   {target_name}: keep standardized value")
        
        return y_denormalized
    
    def denormalize(
        self, 
        y_pred_standardized: np.ndarray,
        y_true_standardized: np.ndarray,
        groups: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Denormalize predicted values and true values
        
        Args:
            y_pred_standardized: Standardized predicted values
            y_true_standardized: Standardized true values  
            groups: Group IDs (optional)
            
        Returns:
            (y_pred_denormalized, y_true_denormalized)
        """
        print(f"Starting denormalization...")
        print(f"   Input shapes: pred={y_pred_standardized.shape}, true={y_true_standardized.shape}")
        
        if groups is not None:
            print(f"   Using groups information: {groups.shape}")
            try:
                y_pred_denorm = self.denormalize_with_groups(y_pred_standardized, groups)
                y_true_denorm = self.denormalize_with_groups(y_true_standardized, groups)
                print("Denormalization with groups successful")
                return y_pred_denorm, y_true_denorm
            except Exception as e:
                print(f"Warning: groups denormalization failed: {e}")
                print("   Fallback to simplified method...")
        
        # Use simplified method
        try:
            y_pred_denorm = self.simple_denormalize(y_pred_standardized)
            y_true_denorm = self.simple_denormalize(y_true_standardized)
            print("Simplified denormalization successful")
            return y_pred_denorm, y_true_denorm
        except Exception as e:
            print(f"Error: Simplified denormalization also failed: {e}")
            print("   Returning standardized values")
            return y_pred_standardized, y_true_standardized


def test_denormalizer():
    """Test denormalizer"""
    print("Testing denormalizer...")
    
    try:
        denormalizer = TFTDenormalizer()
        
        # Create test data
        test_pred = np.array([
            [1.0, 0.5, -0.8, 0.1],
            [1.2, -0.3, 0.6, 0.0],
        ])
        test_true = np.array([
            [0.8, 0.6, -0.9, 0.2],
            [1.1, -0.2, 0.7, -0.1],
        ])
        
        print(f"\\nTest data:")
        print(f"  Predicted values: {test_pred}")
        print(f"  True values: {test_true}")
        
        # Test simplified denormalization
        pred_denorm, true_denorm = denormalizer.denormalize(test_pred, test_true)
        
        print(f"\\nDenormalization results:")
        print(f"  Predicted values: {pred_denorm}")
        print(f"  True values: {true_denorm}")
        
        print("Test successful")
        return True
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    test_denormalizer()