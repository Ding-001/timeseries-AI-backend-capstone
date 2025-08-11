import pytest
import asyncio
from unittest.mock import patch, Mock, AsyncMock
from app.chat_core.execute_sql import execute_sql_async


class TestExecuteSQL:
    """Test SQL execution functionality"""

    @pytest.mark.asyncio
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_execute_sql_success(self, mock_connect):
        """Test successful SQL execution"""
        # Mock database connection and results
        mock_conn = AsyncMock()
        mock_connect.return_value = mock_conn
        
        mock_rows = [
            {'id': 1, 'metric': 'CO2', 'value': 450.5},
            {'id': 2, 'metric': 'CO2', 'value': 480.2}
        ]
        mock_conn.fetch.return_value = mock_rows
        
        sql = "SELECT id, metric, value FROM iaq_fact_v2 WHERE metric = 'CO2'"
        result = await execute_sql_async(sql)
        
        assert result == mock_rows
        assert mock_conn.fetch.called
        assert mock_conn.close.called

    @pytest.mark.asyncio
    async def test_execute_sql_non_select_query(self):
        """Test that non-SELECT queries are rejected"""
        dangerous_queries = [
            "INSERT INTO iaq_fact_v2 VALUES (1, 'CO2', 500)",
            "UPDATE iaq_fact_v2 SET value = 1000",
            "DELETE FROM iaq_fact_v2",
            "DROP TABLE iaq_fact_v2",
            "CREATE TABLE test (id INT)"
        ]
        
        for query in dangerous_queries:
            result = await execute_sql_async(query)
            assert result is None

    @pytest.mark.asyncio
    async def test_execute_sql_select_with_markdown(self):
        """Test SQL execution with markdown code blocks"""
        # Mock database connection
        with patch('app.chat_core.execute_sql.asyncpg.connect') as mock_connect:
            mock_conn = AsyncMock()
            mock_connect.return_value = mock_conn
            mock_conn.fetch.return_value = [{'count': 10}]
            
            # Test with markdown code blocks
            sql_with_markdown = "```sql\nSELECT COUNT(*) as count FROM iaq_fact_v2\n```"
            result = await execute_sql_async(sql_with_markdown)
            
            # Should strip markdown and execute
            assert result == [{'count': 10}]
            # Verify the cleaned SQL was used
            mock_conn.fetch.assert_called_with("SELECT COUNT(*) as count FROM iaq_fact_v2")

    @pytest.mark.asyncio
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_execute_sql_database_error(self, mock_connect):
        """Test handling of database errors"""
        mock_connect.side_effect = Exception("Database connection failed")
        
        sql = "SELECT * FROM iaq_fact_v2"
        result = await execute_sql_async(sql)
        
        assert result is None

    @pytest.mark.asyncio
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_execute_sql_query_error(self, mock_connect):
        """Test handling of SQL query errors"""
        mock_conn = AsyncMock()
        mock_connect.return_value = mock_conn
        mock_conn.fetch.side_effect = Exception("Syntax error in SQL")
        
        sql = "SELECT invalid_column FROM iaq_fact_v2"
        result = await execute_sql_async(sql)
        
        assert result is None
        assert mock_conn.close.called

    @pytest.mark.asyncio
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_execute_sql_empty_result(self, mock_connect):
        """Test handling of empty query results"""
        mock_conn = AsyncMock()
        mock_connect.return_value = mock_conn
        mock_conn.fetch.return_value = []
        
        sql = "SELECT * FROM iaq_fact_v2 WHERE 1 = 0"
        result = await execute_sql_async(sql)
        
        assert result == []

    @pytest.mark.asyncio
    @patch.dict('os.environ', {
        'POSTGRES_SERVER': 'test-host',
        'POSTGRES_PORT': '5433',
        'POSTGRES_USER': 'test-user',
        'POSTGRES_PASSWORD': 'test-pass',
        'POSTGRES_DB': 'test-db'
    })
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_database_connection_parameters(self, mock_connect):
        """Test that database connection uses environment variables"""
        mock_conn = AsyncMock()
        mock_connect.return_value = mock_conn
        mock_conn.fetch.return_value = []
        
        await execute_sql_async("SELECT 1")
        
        # Verify connection was called with correct parameters
        mock_connect.assert_called_once_with(
            host='test-host',
            port=5433,
            user='test-user',
            password='test-pass',
            database='test-db'
        )

    @pytest.mark.asyncio
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_connection_cleanup(self, mock_connect):
        """Test that database connection is properly closed"""
        mock_conn = AsyncMock()
        mock_connect.return_value = mock_conn
        mock_conn.fetch.return_value = [{'test': 1}]
        
        await execute_sql_async("SELECT 1 as test")
        
        # Verify connection was closed
        mock_conn.close.assert_called_once()

    @pytest.mark.asyncio
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_connection_cleanup_on_error(self, mock_connect):
        """Test that connection is closed even when query fails"""
        mock_conn = AsyncMock()
        mock_connect.return_value = mock_conn
        mock_conn.fetch.side_effect = Exception("Query failed")
        
        await execute_sql_async("SELECT invalid")
        
        # Connection should still be closed despite error
        mock_conn.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_sql_case_insensitive_validation(self):
        """Test that SELECT validation is case insensitive"""
        test_queries = [
            "select * from table",
            "SELECT * FROM table", 
            "Select id from table",
            "  SELECT COUNT(*) FROM table  ",
            "\nSELECT\n* FROM table"
        ]
        
        with patch('app.chat_core.execute_sql.asyncpg.connect') as mock_connect:
            mock_conn = AsyncMock()
            mock_connect.return_value = mock_conn
            mock_conn.fetch.return_value = []
            
            for query in test_queries:
                result = await execute_sql_async(query)
                assert result == []  # Should not be None (which indicates rejection)

    @pytest.mark.asyncio
    async def test_whitespace_in_sql(self):
        """Test handling of SQL with various whitespace"""
        test_cases = [
            "   SELECT * FROM table   ",
            "\n\nSELECT * FROM table\n\n",
            "\t\tSELECT * FROM table\t\t"
        ]
        
        with patch('app.chat_core.execute_sql.asyncpg.connect') as mock_connect:
            mock_conn = AsyncMock()
            mock_connect.return_value = mock_conn
            mock_conn.fetch.return_value = []
            
            for sql in test_cases:
                result = await execute_sql_async(sql)
                assert result == []  # Should not be rejected

    @pytest.mark.asyncio
    @patch('app.chat_core.execute_sql.asyncpg.connect')
    async def test_row_to_dict_conversion(self, mock_connect):
        """Test that asyncpg Row objects are converted to dictionaries"""
        mock_conn = AsyncMock()
        mock_connect.return_value = mock_conn
        
        # Create mock Row objects (asyncpg returns Row objects, not dicts)
        mock_row1 = Mock()
        mock_row2 = Mock()
        
        # Mock the dict() conversion
        def mock_dict(row):
            if row == mock_row1:
                return {'id': 1, 'value': 100}
            elif row == mock_row2:
                return {'id': 2, 'value': 200}
        
        with patch('builtins.dict', side_effect=mock_dict):
            mock_conn.fetch.return_value = [mock_row1, mock_row2]
            
            result = await execute_sql_async("SELECT id, value FROM test")
            
            expected = [{'id': 1, 'value': 100}, {'id': 2, 'value': 200}]
            assert result == expected