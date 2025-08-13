#!/usr/bin/env python3
"""
Superset Dashboard Setup Script
Automatically configure ETL data sources and create IAQ monitoring dashboards
"""

import requests
import json
import time
from datetime import datetime

# Superset configuration
SUPERSET_URL = "http://localhost:8088"
USERNAME = "admin"
PASSWORD = "admin"

# ETL database configuration (from docker container)
ETL_DB_CONFIG = {
    "database_name": "ETL Database",
    "sqlalchemy_uri": "postgresql://postgres:postgres@etl_db_1:5432/app",
    "expose_in_sqllab": True,
    "allow_run_async": True,
    "allow_dml": False,
}


class SupersetAPI:
    def __init__(self, base_url, username, password):
        self.base_url = base_url
        self.session = requests.Session()
        self.csrf_token = None
        self.login(username, password)

    def login(self, username, password):
        """Login to Superset to get authentication"""
        print("Logging in to Superset...")

        # Get login page and CSRF token
        login_page = self.session.get(f"{self.base_url}/login/")
        if login_page.status_code != 200:
            raise Exception(
                f"Cannot access login page: {login_page.status_code}")

        # Extract CSRF token
        if 'csrf_token' in login_page.text:
            import re
            csrf_match = re.search(
                r'name="csrf_token" value="([^"]+)"', login_page.text)
            if csrf_match:
                self.csrf_token = csrf_match.group(1)

        # Login
        login_data = {
            "username": username,
            "password": password,
            "csrf_token": self.csrf_token
        }

        login_response = self.session.post(
            f"{self.base_url}/login/",
            data=login_data,
            allow_redirects=False
        )

        if login_response.status_code not in [200, 302]:
            raise Exception(f"Login failed: {login_response.status_code}")

        print("Login successful")

    def create_database(self, config):
        """Create database connection"""
        print(f"Creating database connection: {config['database_name']}")

        # Check if it already exists
        existing_db = self.session.get(f"{self.base_url}/api/v1/database/")
        if existing_db.status_code == 200:
            databases = existing_db.json().get('result', [])
            for db in databases:
                if db['database_name'] == config['database_name']:
                    print(
                        f"Database connection already exists: {config['database_name']}")
                    return db['id']

        # Create new database connection
        db_data = {
            "database_name": config['database_name'],
            "sqlalchemy_uri": config['sqlalchemy_uri'],
            "expose_in_sqllab": config.get('expose_in_sqllab', True),
            "allow_run_async": config.get('allow_run_async', True),
            "allow_dml": config.get('allow_dml', False),
        }

        response = self.session.post(
            f"{self.base_url}/api/v1/database/",
            json=db_data,
            headers={'Content-Type': 'application/json'}
        )

        if response.status_code == 201:
            db_id = response.json()['id']
            print(f"Database connection created successfully: ID {db_id}")
            return db_id
        else:
            print(
                f"Database connection creation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None

    def test_database_connection(self, db_id):
        """Test database connection"""
        print("Testing database connection...")

        response = self.session.post(
            f"{self.base_url}/api/v1/database/{db_id}/test_connection")

        if response.status_code == 200:
            print("Database connection test successful")
            return True
        else:
            print(f"Database connection test failed: {response.status_code}")
            return False

    def create_dataset(self, db_id, table_name, schema="public"):
        """Create dataset"""
        print(f"Creating dataset: {schema}.{table_name}")

        # Check if it already exists
        existing_datasets = self.session.get(
            f"{self.base_url}/api/v1/dataset/")
        if existing_datasets.status_code == 200:
            datasets = existing_datasets.json().get('result', [])
            for dataset in datasets:
                if (dataset.get('table_name') == table_name and
                    dataset.get('schema') == schema and
                        dataset.get('database', {}).get('id') == db_id):
                    print(f"Dataset already exists: {schema}.{table_name}")
                    return dataset['id']

        # Create new dataset
        dataset_data = {
            "database": db_id,
            "schema": schema,
            "table_name": table_name
        }

        response = self.session.post(
            f"{self.base_url}/api/v1/dataset/",
            json=dataset_data,
            headers={'Content-Type': 'application/json'}
        )

        if response.status_code == 201:
            dataset_id = response.json()['id']
            print(f"Dataset created successfully: ID {dataset_id}")
            return dataset_id
        else:
            print(f"Dataset creation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None


def main():
    print("Starting to set up Superset Dashboard...")

    try:
        # Initialize API client
        api = SupersetAPI(SUPERSET_URL, USERNAME, PASSWORD)

        # connect database
        db_id = api.create_database(ETL_DB_CONFIG)
        if not db_id:
            print("Cannot create database connection, exiting")
            return

        # Test connection
        if not api.test_database_connection(db_id):
            print("Database connection test failed, exiting")
            return

        # Create dataset
        datasets = []

        # IAQ wide table dataset
        iaq_wide_id = api.create_dataset(db_id, "iaq_wide_v2")
        if iaq_wide_id:
            datasets.append(("IAQ Wide Table", iaq_wide_id))

        # IAQ fact table dataset
        iaq_fact_id = api.create_dataset(db_id, "iaq_fact_v2")
        if iaq_fact_id:
            datasets.append(("IAQ Fact Table", iaq_fact_id))

        print(f"\nSetup completed!")
        print(f"Database ID: {db_id}")
        print(f"Created datasets: {len(datasets)}")
        for name, dataset_id in datasets:
            print(f"- {name}: ID {dataset_id}")

        print(f"\nNow can create charts in Superset:")
        print(f"Access: {SUPERSET_URL}")
        print(f"Username: {USERNAME}")
        print(f"Password: {PASSWORD}")

        # provide chart suggestions
        print(f"\nRecommended chart types:")
        print(f"1. Time series chart - CO2/temperature/humidity over time")
        print(f"2. Heatmap - Comparison of environmental indicators in different rooms")
        print(f"3. Bar chart - Room occupancy rate comparison")
        print(f"4. Scatter plot - Temperature and humidity correlation")
        print(f"5. Time table - Latest data display")

    except Exception as e:
        print(f"Error during setup: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
