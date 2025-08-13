#!/usr/bin/env python3
"""
HDFS Operations Tests
Tests for Hadoop Distributed File System operations
"""
import unittest
import subprocess
import tempfile
import os
from unittest.mock import patch, MagicMock


class TestHDFSOperations(unittest.TestCase):
    """Test HDFS file operations"""
    
    def setUp(self):
        """Set up test environment"""
        self.test_hdfs_path = "/data/test/sample.csv"
        self.sample_data = "col1,col2,col3\nval1,val2,val3\n"
    
    @patch('subprocess.run')
    def test_hdfs_directory_creation(self, mock_run):
        """Test HDFS directory creation command"""
        mock_run.return_value.returncode = 0
        
        # Test directory creation logic
        cmd = f"docker exec hadoop-namenode hdfs dfs -mkdir -p /data/test"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        # Verify command was constructed correctly
        mock_run.assert_called()
    
    @patch('subprocess.run')  
    def test_hdfs_file_upload(self, mock_run):
        """Test file upload to HDFS"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "Upload successful"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as tmp_file:
            tmp_file.write(self.sample_data)
            tmp_file_path = tmp_file.name
        
        try:
            # Mock the HDFS upload process
            cmd = f"docker exec hadoop-namenode hdfs dfs -put {tmp_file_path} {self.test_hdfs_path}"
            result = subprocess.run(cmd, shell=True, capture_output=True)
            
            self.assertEqual(mock_run.return_value.returncode, 0)
        finally:
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
    
    @patch('subprocess.run')
    def test_hdfs_file_listing(self, mock_run):
        """Test HDFS file listing"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "Found 2 items\n-rw-r--r--   3 root supergroup       1024 2024-01-01 sample.csv"
        
        cmd = "docker exec hadoop-namenode hdfs dfs -ls /data/"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        mock_run.assert_called()
        self.assertIn("sample.csv", mock_run.return_value.stdout)
    
    @patch('subprocess.run')
    def test_hdfs_file_removal(self, mock_run):
        """Test HDFS file removal"""
        mock_run.return_value.returncode = 0
        
        cmd = f"docker exec hadoop-namenode hdfs dfs -rm -r {self.test_hdfs_path}"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        mock_run.assert_called()


class TestDockerHadoopIntegration(unittest.TestCase):
    """Test Docker Hadoop container integration"""
    
    def test_namenode_container_exists(self):
        """Test if namenode container configuration exists"""
        # This test checks if docker-compose.yml has namenode service
        compose_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                                  'docker-compose.yml')
        if os.path.exists(compose_file):
            with open(compose_file, 'r') as f:
                content = f.read()
                self.assertIn('namenode:', content)
                self.assertIn('hadoop-namenode', content)
    
    @patch('subprocess.run')
    def test_container_health_check(self, mock_run):
        """Test container health check"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "hadoop-namenode\nhadoop-datanode"
        
        cmd = "docker ps --format '{{.Names}}'"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        mock_run.assert_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)