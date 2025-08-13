#!/usr/bin/env python3
"""
Merge existing room data with enhanced IAQ knowledge
"""
import json
import random
from pathlib import Path

def load_jsonl(file_path):
    """Load JSONL file"""
    data = []
    with open(file_path, 'r') as f:
        for line in f:
            data.append(json.loads(line.strip()))
    return data

def save_jsonl(data, file_path):
    """Save JSONL file"""
    with open(file_path, 'w') as f:
        for item in data:
            f.write(json.dumps(item) + '\n')

def merge_datasets():
    """Merge original room data with enhanced IAQ knowledge"""
    
    # Load original training data
    original_train_path = "../train/iaq_dataset_train.jsonl"
    original_val_path = "../train/iaq_dataset_val.jsonl"
    enhanced_path = "enhanced_iaq_knowledge.jsonl"
    
    print("Loading original datasets...")
    original_train = load_jsonl(original_train_path)
    original_val = load_jsonl(original_val_path)
    enhanced = load_jsonl(enhanced_path)
    
    print(f"Original training samples: {len(original_train)}")
    print(f"Original validation samples: {len(original_val)}")
    print(f"Enhanced knowledge samples: {len(enhanced)}")
    
    # Combine all data
    all_data = original_train + original_val + enhanced
    
    print(f"Total combined samples: {len(all_data)}")
    
    # Shuffle the combined dataset
    random.seed(42)  # For reproducibility
    random.shuffle(all_data)
    
    # Split into train/val (90/10 split)
    split_idx = int(len(all_data) * 0.9)
    new_train = all_data[:split_idx]
    new_val = all_data[split_idx:]
    
    print(f"New training samples: {len(new_train)}")
    print(f"New validation samples: {len(new_val)}")
    
    # Save merged datasets
    save_jsonl(new_train, "merged_iaq_train.jsonl")
    save_jsonl(new_val, "merged_iaq_val.jsonl")
    
    print("\nMerged datasets created:")
    print("- merged_iaq_train.jsonl")
    print("- merged_iaq_val.jsonl")
    
    # Show sample from enhanced knowledge
    print(f"\nSample enhanced knowledge entries:")
    enhanced_in_train = [item for item in new_train if "What is" in item["instruction"] or "Why" in item["instruction"]]
    for i in range(min(3, len(enhanced_in_train))):
        print(f"\n{i+1}. Q: {enhanced_in_train[i]['instruction']}")
        print(f"   A: {enhanced_in_train[i]['output'][:80]}...")
    
    return len(new_train), len(new_val)

if __name__ == "__main__":
    train_count, val_count = merge_datasets()
    print(f"\nDataset Summary:")
    print(f"Training samples: {train_count}")
    print(f"Validation samples: {val_count}")
    print(f"Total samples: {train_count + val_count}")
    
    enhancement_ratio = 71 / (1476 + 165) * 100
    print(f"Knowledge enhancement: +{enhancement_ratio:.1f}% professional content")