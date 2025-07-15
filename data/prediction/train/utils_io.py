from pathlib import Path
import json
import pandas as pd
import os
from typing import Union

def ensure_dir(path: Union[str, Path]) -> Path:
    """
    Ensure that a directory exists, creating it if necessary.
    
    Args:
        path: Path to the directory to ensure exists
        
    Returns:
        Path object for the directory
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p

def save_json(obj, file_path: Union[str, Path], indent: int = 2):
    """
    Save an object as a JSON file.
    
    Args:
        obj: Object to save
        file_path: Path to save the JSON file to
        indent: Number of spaces to indent JSON
    """
    with open(file_path, "w", encoding="utf-8") as fp:
        json.dump(obj, fp, indent=indent, ensure_ascii=False)
        
def save_metrics_csv(metrics: dict, file_path: Union[str, Path]):
    """
    Save metrics dictionary as a CSV file.
    
    Args:
        metrics: Dictionary of metrics, format: {target: {metric_name: value}}
        file_path: Path to save the CSV file to
    """
    # Convert nested dict to flat DataFrame
    rows = []
    for target, values in metrics.items():
        row = {"target": target}
        row.update(values)
        rows.append(row)
    
    df = pd.DataFrame(rows)
    df.to_csv(file_path, index=False) 