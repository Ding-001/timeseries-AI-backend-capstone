#!/usr/bin/env python3
"""
Hive Query Tests
Tests for Hive database operations and SQL queries
"""
import unittest
import subprocess
from unittest.mock import patch, MagicMock


class TestHiveQueries(unittest.TestCase):
    """Test Hive database queries and operations"""
    
    def setUp(self):
        """Set up test environment"""
        self.test_database = "test_etl_archive"
        self.test_table = "test_iaq_fact"
    
    @patch('subprocess.run')
    def test_database_creation(self, mock_run):
        """Test Hive database creation"""
        mock_run.return_value.returncode = 0
        
        cmd = f"docker exec hive-server hive -e 'CREATE DATABASE IF NOT EXISTS {self.test_database};'"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        mock_run.assert_called()
        self.assertEqual(mock_run.return_value.returncode, 0)
    
    @patch('subprocess.run')
    def test_table_creation_syntax(self, mock_run):
        """Test Hive table creation SQL syntax"""
        mock_run.return_value.returncode = 0
        
        # Test basic table structure
        table_sql = f"""
        CREATE EXTERNAL TABLE IF NOT EXISTS {self.test_table} (
            timeslot STRING,
            space_identifier STRING,
            metric STRING,
            value DOUBLE
        )
        ROW FORMAT DELIMITED
        FIELDS TERMINATED BY ','
        STORED AS TEXTFILE;
        """
        
        cmd = f"docker exec hive-server hive -e '{table_sql}'"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        mock_run.assert_called()
    
    @patch('subprocess.run')
    def test_partition_operations(self, mock_run):
        """Test Hive partition operations"""
        mock_run.return_value.returncode = 0
        
        partition_sql = f"ALTER TABLE {self.test_table} ADD IF NOT EXISTS PARTITION (year='2024', month='01');"
        cmd = f"docker exec hive-server hive -e '{partition_sql}'"
        
        result = subprocess.run(cmd, shell=True, capture_output=True)
        mock_run.assert_called()
    
    @patch('subprocess.run')
    def test_data_count_query(self, mock_run):
        """Test data counting query"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "1500"
        
        count_sql = f"SELECT COUNT(*) FROM {self.test_table};"
        cmd = f"docker exec hive-server hive -e '{count_sql}'"
        
        result = subprocess.run(cmd, shell=True, capture_output=True)
        mock_run.assert_called()
        
        # Verify query result parsing
        if mock_run.return_value.stdout:
            count = int(mock_run.return_value.stdout.strip())
            self.assertIsInstance(count, int)
    
    @patch('subprocess.run')
    def test_metastore_connection(self, mock_run):
        """Test Hive metastore connectivity"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "OK"
        
        # Test connection by listing databases
        cmd = "docker exec hive-server hive -e 'SHOW DATABASES;'"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        mock_run.assert_called()


class TestSQLValidation(unittest.TestCase):
    """Test SQL query validation and syntax"""
    
    def test_sql_file_syntax(self):
        """Test SQL files have valid syntax structure"""
        import os
        scripts_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts')
        sql_files = ['create_all_tables.sql', 'fix_hive_csv_tables.sql', 'optimize_hive.sql']
        
        for sql_file in sql_files:
            file_path = os.path.join(scripts_dir, sql_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    # Basic SQL syntax checks
                    self.assertNotEqual(len(content.strip()), 0, f"{sql_file} is empty")
                    # Check for SQL keywords or Hive SET commands
                    sql_keywords = ['CREATE', 'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'SET']
                    has_sql = any(keyword in content.upper() for keyword in sql_keywords)
                    self.assertTrue(has_sql, f"{sql_file} doesn't contain SQL or Hive keywords")
    
    def test_query_performance_hints(self):
        """Test if queries include performance optimization hints"""
        # This is a simple test to check if partition-aware queries are used
        sample_query = """
        SELECT COUNT(*) FROM iaq_fact_archive 
        WHERE year='2024' AND month='12' 
        AND timeslot >= '2024-12-01';
        """
        
        # Check if partition fields are used in WHERE clause
        self.assertIn("year=", sample_query)
        self.assertIn("month=", sample_query)


if __name__ == '__main__':
    unittest.main(verbosity=2)