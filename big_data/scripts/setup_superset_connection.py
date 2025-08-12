#!/usr/bin/env python3
"""
Configure Superset connection to Hive data source
Need to run in Superset container or through API calls
"""
import requests
import json
import time


def setup_hive_connection():
    """Setup Hive connection"""

    # Superset configuration
    superset_url = "http://localhost:8088"
    admin_username = "admin"
    admin_password = "admin"

    # login to get token
    login_data = {
        "username": admin_username,
        "password": admin_password,
        "provider": "db"
    }

    session = requests.Session()

    try:
        # login
        login_response = session.post(
            f"{superset_url}/api/v1/security/login", json=login_data)
        if login_response.status_code != 200:
            print(f"Login failed: {login_response.text}")
            return False

        # get CSRF token
        csrf_response = session.get(
            f"{superset_url}/api/v1/security/csrf_token")
        csrf_token = csrf_response.json().get('result')

        # set header
        headers = {
            'X-CSRFToken': csrf_token,
            'Content-Type': 'application/json'
        }

        # Hive connection configuration
        hive_config = {
            "database_name": "Hive IAQ Archive",
            "sqlalchemy_uri": "hive://hive@hive-server:10000/iaq_archive",
            "cache_timeout": 3600,
            "expose_in_sqllab": True,
            "allow_run_async": True,
            "allow_ctas": True,
            "allow_cvas": True,
            "allow_dml": False,
            "configuration_method": "sqlalchemy_form",
            "driver": "hive",
            "extra": json.dumps({
                "metadata_params": {},
                "engine_params": {
                    "connect_args": {
                        "auth": "NONE"
                    }
                }
            })
        }

        # create database connection
        db_response = session.post(
            f"{superset_url}/api/v1/database/",
            json=hive_config,
            headers=headers
        )

        if db_response.status_code == 201:
            print("Hive data source added successfully!")
            db_id = db_response.json().get('id')

            # test connection
            test_response = session.post(
                f"{superset_url}/api/v1/database/{db_id}/test_connection",
                headers=headers
            )

            if test_response.status_code == 200:
                print("Hive connection test successful!")
            else:
                print(f"Hive connection test failed: {test_response.text}")

            return True
        else:
            print(f"Failed to add Hive data source: {db_response.text}")
            return False

    except Exception as e:
        print(f"Error during configuration: {e}")
        return False


def create_sample_dataset():
    """Create sample dataset"""
    print("Creating sample dataset...")

    # here can add code to create Dataset and Chart
    # since Superset API is complex, recommend manual creation in UI

    sample_queries = [
        """
        -- Daily IAQ data trend
        SELECT 
            DATE(timeslot) as date,
            space_identifier,
            AVG(CASE WHEN metric = 'temperature' THEN value END) as avg_temp,
            AVG(CASE WHEN metric = 'humidity' THEN value END) as avg_humidity,
            AVG(CASE WHEN metric = 'co2' THEN value END) as avg_co2
        FROM iaq_archive.iaq_fact_archive
        WHERE year = 2024 AND month = 12
        GROUP BY DATE(timeslot), space_identifier
        ORDER BY date DESC;
        """,

        """
        -- Room environment quality comparison
        SELECT 
            space_identifier,
            year, month,
            AVG(temperature) as avg_temperature,
            AVG(humidity) as avg_humidity,
            AVG(co2) as avg_co2,
            COUNT(*) as record_count
        FROM iaq_archive.iaq_wide_archive
        WHERE year = 2024 AND month = 12
        GROUP BY space_identifier, year, month
        ORDER BY avg_co2 DESC;
        """,

        """
        -- Historical data monthly statistics
        SELECT 
            year, month,
            COUNT(DISTINCT space_identifier) as room_count,
            COUNT(*) as total_records,
            MIN(timeslot) as earliest_record,
            MAX(timeslot) as latest_record
        FROM iaq_archive.iaq_fact_archive
        GROUP BY year, month
        ORDER BY year DESC, month DESC;
        """
    ]

    print("Sample query statements:")
    for i, query in enumerate(sample_queries, 1):
        print(f"\n=== Query {i} ===")
        print(query.strip())


if __name__ == '__main__':
    print("Configuring Superset connection to Hive...")

    # wait for Superset to start
    print("Waiting for Superset service to start...")
    time.sleep(10)

    if setup_hive_connection():
        create_sample_dataset()
        print(
            "\nConfiguration completed! Please visit http://localhost:8088 to view Superset")
        print("Username: admin")
        print("Password: admin")
        print("\nIn SQL Lab you can use the above sample queries to test Hive connection")
    else:
        print("Configuration failed, please check Superset service status")
