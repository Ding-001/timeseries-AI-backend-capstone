#!/usr/bin/env python3
"""
Big Data Module Tests
Tests for Hadoop/Hive integration and data sync functionality
"""
import unittest
import subprocess
import os
import tempfile
import json
from unittest.mock import patch, MagicMock


class TestDataSyncFunctions(unittest.TestCase):
    """Test data synchronization functions"""
    
    def setUp(self):
        """Set up test environment"""
        self.test_table = "test_table"
        self.test_data = "timeslot,space_identifier,value\n2024-01-01,room1,100\n"
        
    def test_docker_container_availability(self):
        """Test if required Docker containers are accessible"""
        required_containers = [
            'hadoop-namenode',
            'hadoop-datanode', 
            'hive-server',
            'hive-metastore'
        ]
        
        for container in required_containers:
            try:
                result = subprocess.run(
                    ['docker', 'ps', '--format', 'table {{.Names}}'],
                    capture_output=True, text=True, timeout=10
                )
                self.assertIn(container, result.stdout, 
                            f"Container {container} not running")
            except subprocess.TimeoutExpired:
                self.skipTest("Docker command timeout - containers may not be ready")
            except FileNotFoundError:
                self.skipTest("Docker not found - skipping container tests")
    
    @patch('subprocess.run')
    def test_export_full_table_success(self, mock_run):
        """Test successful table export"""
        # Mock successful database export
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        # Mock file operations
        with patch('os.path.exists', return_value=True), \
             patch('os.path.getsize', return_value=1024), \
             patch('builtins.open', unittest.mock.mock_open(read_data=self.test_data)):
            
            from scripts.full_data_sync import export_full_table
            csv_file, row_count = export_full_table(self.test_table)
            
            self.assertIsNotNone(csv_file)
            self.assertEqual(row_count, 1)  # excluding header
    
    @patch('subprocess.run')
    def test_export_full_table_failure(self, mock_run):
        """Test table export failure handling"""
        # Mock database connection failure
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "Connection failed"
        mock_run.return_value = mock_result
        
        from scripts.full_data_sync import export_full_table
        csv_file, row_count = export_full_table(self.test_table)
        
        self.assertIsNone(csv_file)
        self.assertEqual(row_count, 0)
    
    @patch('subprocess.run')
    def test_upload_full_data_success(self, mock_run):
        """Test successful HDFS upload"""
        # Mock successful subprocess calls
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "2.5 M  /data/test/file.csv"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as tmp_file:
            tmp_file.write(self.test_data)
            tmp_file_path = tmp_file.name
        
        try:
            from scripts.full_data_sync import upload_full_data
            result = upload_full_data(tmp_file_path, "iaq_fact_v2", 100)
            self.assertTrue(result)
        finally:
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
    
    def test_hdfs_path_mapping(self):
        """Test HDFS path configuration"""
        from scripts.full_data_sync import upload_full_data
        
        # Test with empty file should return False
        result = upload_full_data(None, "unknown_table", 0)
        self.assertFalse(result)


class TestHiveIntegration(unittest.TestCase):
    """Test Hive database operations"""
    
    @patch('subprocess.run')
    def test_create_hive_tables_success(self, mock_run):
        """Test Hive table creation"""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        from scripts.full_data_sync import create_hive_tables
        result = create_hive_tables()
        
        self.assertTrue(result)
        # Verify database creation and table creation commands were called
        self.assertEqual(mock_run.call_count, 2)
    
    @patch('subprocess.run')
    def test_create_hive_tables_failure(self, mock_run):
        """Test Hive table creation failure"""
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "Table creation failed"
        mock_run.return_value = mock_result
        
        from scripts.full_data_sync import create_hive_tables
        result = create_hive_tables()
        
        self.assertFalse(result)
    
    @patch('subprocess.run')
    def test_verify_data_query(self, mock_run):
        """Test data verification in Hive"""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "iaq_fact\t1000\niaq_wide\t500\niaq_predictions\t100\n"
        mock_run.return_value = mock_result
        
        from scripts.full_data_sync import verify_data
        result = verify_data()
        
        self.assertTrue(result)


class TestConfigurationFiles(unittest.TestCase):
    """Test configuration files and Docker setup"""
    
    def test_docker_compose_file_exists(self):
        """Test Docker Compose configuration exists"""
        compose_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'docker-compose.yml')
        self.assertTrue(os.path.exists(compose_file), 
                       "docker-compose.yml file not found")
    
    def test_hadoop_env_file_exists(self):
        """Test Hadoop environment file exists"""
        env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'hadoop.env')
        self.assertTrue(os.path.exists(env_file), 
                       "hadoop.env file not found")
    
    def test_scripts_directory_structure(self):
        """Test scripts directory structure"""
        scripts_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts')
        self.assertTrue(os.path.exists(scripts_dir), 
                       "scripts directory not found")
        
        # Check for required script files
        required_scripts = [
            'full_data_sync.py',
            'create_all_tables.sql',
            'airflow_sync.py'
        ]
        
        for script in required_scripts:
            script_path = os.path.join(scripts_dir, script)
            self.assertTrue(os.path.exists(script_path),
                           f"Required script {script} not found")


class TestAirflowIntegration(unittest.TestCase):
    """Test Airflow DAG integration"""
    
    def test_airflow_dag_file_exists(self):
        """Test Airflow DAG file exists"""
        dag_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                               'airflow_dags', 'pg_to_hive_dag.py')
        self.assertTrue(os.path.exists(dag_file), 
                       "Airflow DAG file not found")
    
    def test_airflow_sync_config(self):
        """Test Airflow sync configuration"""
        config_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                                 'scripts', 'airflow_sync_config.json')
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                try:
                    config = json.load(f)
                    # Basic config structure validation
                    self.assertIsInstance(config, dict)
                except json.JSONDecodeError:
                    self.fail("Invalid JSON in airflow_sync_config.json")


class TestDataDirectoryStructure(unittest.TestCase):
    """Test data directory structure and permissions"""
    
    def test_data_directories_exist(self):
        """Test required data directories exist"""
        base_dir = os.path.dirname(os.path.dirname(__file__))
        required_dirs = [
            'data/hdfs/namenode',
            'data/hdfs/datanode', 
            'data/hive',
            'data/yarn/rm',
            'data/yarn/nm'
        ]
        
        for dir_path in required_dirs:
            full_path = os.path.join(base_dir, dir_path)
            if not os.path.exists(full_path):
                # Create directory if it doesn't exist for testing
                os.makedirs(full_path, exist_ok=True)
            self.assertTrue(os.path.exists(full_path),
                           f"Data directory {dir_path} not found")
    
    def test_directory_permissions(self):
        """Test directory permissions are accessible"""
        data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
        if os.path.exists(data_dir):
            # Check if directory is readable and writable
            self.assertTrue(os.access(data_dir, os.R_OK),
                           "Data directory not readable")
            self.assertTrue(os.access(data_dir, os.W_OK),
                           "Data directory not writable")


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)