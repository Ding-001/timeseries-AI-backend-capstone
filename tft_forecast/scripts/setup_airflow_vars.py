#!/usr/bin/env python3
"""
Script to set Airflow environment variables
Create setup instructions when Airflow Web UI is unavailable
"""

import json
from pathlib import Path

def generate_airflow_variables():
    """Generate Airflow variables to be set"""
    
    variables = {
        # Project path config
        "TFT_PROJECT_PATH": "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast",
        
        # Database config
        "DB_HOST": "localhost",
        "DB_PORT": "5433",
        "DB_NAME": "app", 
        "DB_USER": "postgres",
        "DB_PASSWORD": "changethis",
        
        # Model config
        "MIN_QUALITY_SCORE": "70.0",
        "MODEL_PERFORMANCE_THRESHOLD": "20.0",
        
        # Training config
        "TRAINING_EPOCHS": "50",
        "TRAINING_BATCH_SIZE": "64",
        
        # Deployment config
        "SHADOW_DEPLOYMENT_DURATION_HOURS": "72",
        "AUTO_PROMOTION_THRESHOLD": "15.0",
        
        # Notification config
        "ADMIN_EMAIL": "admin@yourcompany.com",
        "ALERT_EMAIL": "alerts@yourcompany.com",
        
        # System config
        "MAX_CPU_USAGE": "90",
        "MAX_MEMORY_USAGE": "95",
        "MAX_DISK_USAGE": "95"
    }
    
    return variables

def generate_setup_commands():
    """Generate setup commands"""
    variables = generate_airflow_variables()
    
    commands = []
    for key, value in variables.items():
        # Use airflow variables set command
        commands.append(f'airflow variables set {key} "{value}"')
    
    return commands

def main():
    """Main function"""
    print("TFT Airflow environment variable setup guide")
    print("=" * 50)
    
    variables = generate_airflow_variables()
    commands = generate_setup_commands()
    
    # Save variables to JSON file (correct Airflow directory)
    airflow_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow")
    vars_file = airflow_dir / "airflow_variables.json"
    with open(vars_file, 'w', encoding='utf-8') as f:
        json.dump(variables, f, indent=2, ensure_ascii=False)
    
    print(f"Variable configuration saved to: {vars_file}")
    
    # Save commands to shell script
    script_file = airflow_dir / "setup_airflow_vars.sh"
    with open(script_file, 'w', encoding='utf-8') as f:
        f.write("#!/bin/bash\n")
        f.write("# TFT Airflow variable setup script\n")
        f.write("# Execute this script inside Airflow container\n\n")
        for cmd in commands:
            f.write(f"{cmd}\n")
        f.write("\necho 'All Airflow variables setup completed!'\n")
    
    print(f"Setup script saved to: {script_file}")
    
    print("\nAirflow variables list:")
    print("-" * 30)
    for key, value in variables.items():
        print(f"{key}: {value}")
    
    print("\nSetup methods:")
    print("1. Method 1: Execute script inside Airflow container")
    print(f"   docker exec -it airflow_airflow-scheduler_1 bash {script_file}")
    
    print("\n2. Method 2: Manual setup (if Web UI is available)")
    print("   Visit http://localhost:8081/variable/list")
    print("   Add the above variables one by one")
    
    print("\n3. Method 3: Use airflow variables import")
    print(f"   airflow variables import {vars_file}")
    
    return 0

if __name__ == "__main__":
    exit(main())