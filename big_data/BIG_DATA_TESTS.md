# Big Data Module Tests

## Overview

This document describes the test suite for the big data module, which handles Hadoop/Hive integration and data synchronization functionality.

## Test Structure

```
big_data/tests/
├── __init__.py              # Test package initialization
├── conftest.py              # Test configuration and fixtures  
├── test_big_data.py         # Main integration tests
├── test_hdfs_operations.py  # HDFS specific tests
└── test_hive_queries.py     # Hive database tests
```

## Test Categories

### 1. Data Synchronization Tests (`test_big_data.py`)

Tests the core data sync functionality between PostgreSQL and Hadoop ecosystem.

**Key Test Cases:**
- `test_docker_container_availability()` - Verifies required containers are running
- `test_export_full_table_success()` - Tests successful database export
- `test_export_full_table_failure()` - Tests failure handling during export
- `test_upload_full_data_success()` - Tests HDFS upload functionality
- `test_hdfs_path_mapping()` - Validates HDFS path configuration

### 2. Hive Integration Tests (`test_big_data.py`)

Tests Hive database operations and table management.

**Key Test Cases:**
- `test_create_hive_tables_success()` - Tests table creation
- `test_create_hive_tables_failure()` - Tests error handling
- `test_verify_data_query()` - Tests data verification queries

### 3. Configuration Tests (`test_big_data.py`)

Validates configuration files and directory structure.

**Key Test Cases:**
- `test_docker_compose_file_exists()` - Checks Docker Compose config
- `test_hadoop_env_file_exists()` - Validates environment file
- `test_scripts_directory_structure()` - Checks required scripts
- `test_data_directories_exist()` - Validates data directory structure

### 4. HDFS Operations Tests (`test_hdfs_operations.py`)

Tests Hadoop Distributed File System operations.

**Key Test Cases:**
- `test_hdfs_directory_creation()` - Tests directory creation
- `test_hdfs_file_upload()` - Tests file upload to HDFS
- `test_hdfs_file_listing()` - Tests file listing operations
- `test_hdfs_file_removal()` - Tests file deletion

### 5. Hive Query Tests (`test_hive_queries.py`)

Tests Hive SQL operations and query syntax.

**Key Test Cases:**
- `test_database_creation()` - Tests database creation
- `test_table_creation_syntax()` - Validates table DDL syntax
- `test_partition_operations()` - Tests partition management
- `test_data_count_query()` - Tests basic query operations
- `test_sql_file_syntax()` - Validates SQL file syntax

## Running Tests

### Prerequisites

1. Docker and Docker Compose installed
2. Python 3.8+ with required packages
3. Hadoop/Hive containers running (optional for mocked tests)

### Basic Test Execution

```bash
# Run all tests
cd big_data/
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_big_data.py -v

# Run with unittest (alternative)
python tests/test_big_data.py
```

### Test with Docker Environment

```bash
# Start big data stack
docker-compose up -d

# Wait for containers to be ready
sleep 30

# Run integration tests
python -m pytest tests/ -v --tb=short

# Stop containers
docker-compose down
```

## Test Configuration

### Environment Variables

Tests can be configured using environment variables:

```bash
export HADOOP_CONF_DIR=/path/to/hadoop/conf
export HIVE_HOME=/path/to/hive
export TEST_TIMEOUT=30
```

### Mock vs Integration Tests

- **Mocked Tests**: Run without Docker containers, test logic only
- **Integration Tests**: Require running containers, test full pipeline

Most tests use mocking by default for faster execution and CI/CD compatibility.

## Expected Test Coverage

The test suite covers:

- Data export from PostgreSQL
- HDFS file operations
- Hive table creation and management  
- Configuration validation
- Error handling and edge cases
- Docker container integration
- SQL syntax validation

## Common Test Patterns

### 1. Mocking Subprocess Calls

```python
@patch('subprocess.run')
def test_docker_command(self, mock_run):
    mock_run.return_value.returncode = 0
    # Test logic here
    mock_run.assert_called()
```

### 2. Temporary File Testing

```python
with tempfile.NamedTemporaryFile(mode='w', delete=False) as tmp_file:
    tmp_file.write(test_data)
    # Test file operations
```

### 3. Configuration Validation

```python
def test_config_file_exists(self):
    config_path = os.path.join(os.path.dirname(__file__), 'config.yml')
    self.assertTrue(os.path.exists(config_path))
```

## Troubleshooting

### Common Issues

1. **Container Not Running**: Ensure Docker containers are started
2. **Permission Denied**: Check file permissions in data directories
3. **Import Errors**: Verify Python path includes project root
4. **Timeout Errors**: Increase timeout values for slow operations

### Debug Mode

Run tests with debug output:

```bash
python -m pytest tests/ -v -s --tb=long
```

### Test Data Cleanup

Tests should clean up temporary files and test data:

```python
def tearDown(self):
    # Cleanup test files
    if os.path.exists(self.temp_file):
        os.unlink(self.temp_file)
```

## Future Improvements

Potential enhancements for the test suite:

1. **Performance Tests**: Add tests for large data volume handling
2. **Network Tests**: Test container communication and port accessibility
3. **Backup/Recovery Tests**: Test data backup and restore procedures
4. **Security Tests**: Validate access controls and authentication
5. **Monitoring Tests**: Test logging and metric collection

## Integration with CI/CD

The test suite is designed to work with continuous integration:

```yaml
# Example CI configuration
test:
  script:
    - docker-compose up -d
    - python -m pytest big_data/tests/ -v
    - docker-compose down
  timeout: 300
```

## Dependencies

Required Python packages for testing:

```
pytest>=6.0
unittest-mock>=1.0
tempfile (built-in)
subprocess (built-in)
```

The tests are kept lightweight and avoid external dependencies where possible to ensure reliable execution across different environments.