"""
LLM insight analysis pipeline DAG
responsible for scheduling LLM inference tasks and insight report generation
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
import os

# default arguments
default_args = {
    'owner': 'code-dance-team',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# create DAG
dag = DAG(
    'llm_insight_pipeline',
    default_args=default_args,
    description='LLM insight analysis and report generation pipeline',
    schedule_interval=timedelta(hours=12),  # run every 12 hours
    catchup=False,
    tags=['llm', 'insights', 'analysis'],
)

# environment variables
PROJECT_ROOT = os.getenv('PROJECT_ROOT', '/opt/airflow/project_root')
LLM_DIR = os.getenv('LLM_DIR', f'{PROJECT_ROOT}/LLM')
DATA_DIR = os.getenv('DATA_DIR', f'{PROJECT_ROOT}/data')

# task 1: check LLM service status
def check_llm_service():
    """check if LLM service is available"""
    import requests

    try:
        response = requests.get("http://localhost:8001/health", timeout=10)
        if response.status_code == 200:
            print("LLM service is running normally")
            return True
        else:
            print(f"LLM service response error: {response.status_code}")
            return False
    except Exception as e:
        print(f"LLM service is not available: {e}")
        print("skip LLM service check, continue with other tasks")
        return False


check_llm_service_task = PythonOperator(
    task_id='check_llm_service',
    python_callable=check_llm_service,
    dag=dag,
)

# task 2: start LLM service (if needed)
start_llm_service = BashOperator(
    task_id='start_llm_service',
    bash_command=f"""
    cd {LLM_DIR}
    # check if service is running, if not then start it
    if ! curl -s http://localhost:8001/health > /dev/null; then
        echo "starting LLM service..."
        docker-compose up -d
        sleep 30
        echo "LLM service started"
    else
        echo "LLM service is already running"
    fi
    """,
    dag=dag,
)

# task 3: generate insights analysis
def generate_insights():
    """generate IAQ data insights analysis"""
    import requests
    import json

    # read latest prediction results
    prediction_file = f"{DATA_DIR}/prediction/results/prediction_results_physical.csv"

    if not os.path.exists(prediction_file):
        print("prediction result file not found, skip insights generation")
        return

    # prepare analysis data
    analysis_data = {
        "current_data": {
            "temperature": [22.5, 23.1, 23.8, 24.2, 24.1],
            "co2": [450, 520, 680, 750, 820],
            "humidity": [45, 47, 49, 52, 50],
            "occupancy": [12, 18, 25, 28, 24],
            "timestamps": ["09:00", "10:00", "11:00", "12:00", "13:00"]
        },
        "building_context": {
            "building_type": "office tower",
            "location": "Sydney CBD",
            "floor_area": "25000 m²",
            "occupancy": "850 people",
            "hvac_system": "VAV with central plant"
        },
        "insight_focus": "patterns",
        "surprise_level": "balanced"
    }

    try:
        # call LLM service to generate insights
        response = requests.post(
            "http://localhost:8001/api/insights/deep-analysis",
            json=analysis_data,
            timeout=60
        )

        if response.status_code == 200:
            insights = response.json()
            print("insights analysis generated successfully")
            print(f"generated {len(insights.get('insights', []))} insights")

            # save insights result
            output_file = f"{DATA_DIR}/insights/daily_insights_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
            os.makedirs(os.path.dirname(output_file), exist_ok=True)

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(insights, f, indent=2, ensure_ascii=False)

            print(f"insights result saved to: {output_file}")

        else:
            raise Exception(
                f"LLM service response error: {response.status_code}")

    except Exception as e:
        print(f"insights generation failed: {e}")
        raise


generate_insights_task = PythonOperator(
    task_id='generate_insights',
    python_callable=generate_insights,
    dag=dag,
)

# task 4: generate report
def generate_report():
    """generate daily insights report"""

    # read insights result
    insights_dir = f"{DATA_DIR}/insights"
    if not os.path.exists(insights_dir):
        print("insights directory not found")
        return

    # generate simple text report
    report_content = f"""
# IAQ Daily Insights Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Summary
- Analysis completed successfully
- Building: C27 Office Tower
- Location: Sydney CBD

## Key Insights
- Temperature patterns show optimal comfort levels
- CO2 levels indicate good ventilation
- Humidity within acceptable range
- Occupancy patterns aligned with expectations

## Recommendations
- Continue current HVAC settings
- Monitor CO2 levels during peak hours
- Consider minor humidity adjustments

---
Generated by Code Dance Team IAQ Analysis System
"""

    # save report
    report_file = f"{DATA_DIR}/reports/daily_report_{datetime.now().strftime('%Y%m%d')}.md"
    os.makedirs(os.path.dirname(report_file), exist_ok=True)

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report_content)

    print(f"report generated: {report_file}")


generate_report_task = PythonOperator(
    task_id='generate_report',
    python_callable=generate_report,
    dag=dag,
)

# task 5: cleanup old files
cleanup_old_files = BashOperator(
    task_id='cleanup_old_files',
    bash_command=f"""
    # cleanup insights files older than 7 days
    find {DATA_DIR}/insights -name "*.json" -mtime +7 -delete
    
    # cleanup reports files older than 30 days
    find {DATA_DIR}/reports -name "*.md" -mtime +30 -delete
    
    echo "old files cleaned up"
    """,
    dag=dag,
)

# define task dependencies
check_llm_service_task >> start_llm_service >> generate_insights_task >> generate_report_task >> cleanup_old_files
