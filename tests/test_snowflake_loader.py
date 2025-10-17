"""
Unit tests for Snowflake loader
"""
import pytest
import pandas as pd
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from include.database.snowflake_loader import SnowflakeLoader


class TestSnowflakeLoader:
    """Test cases for SnowflakeLoader class"""
    
    @pytest.fixture
    def mock_env(self, monkeypatch):
        """Mock environment variables"""
        monkeypatch.setenv('SNOWFLAKE_ACCOUNT', 'test_account')
        monkeypatch.setenv('SNOWFLAKE_USER', 'test_user')
        monkeypatch.setenv('SNOWFLAKE_PASSWORD', 'test_password')
        monkeypatch.setenv('SNOWFLAKE_WAREHOUSE', 'TEST_WH')
        monkeypatch.setenv('SNOWFLAKE_DATABASE', 'TEST_DB')
        monkeypatch.setenv('SNOWFLAKE_SCHEMA', 'TEST_SCHEMA')
    
    @pytest.fixture
    def loader(self, mock_env):
        """Create a SnowflakeLoader instance"""
        return SnowflakeLoader()
    
    @pytest.fixture
    def sample_csv(self, tmp_path):
        """Create a sample CSV file for testing"""
        data = {
            'timestamp': ['2024-01-01 00:00:00', '2024-01-01 01:00:00'],
            'temperature_c': [25.5, 26.0],
            'humidity_pct': [70, 72],
            'precipitation_mm': [0.0, 0.5],
            'wind_speed_kmh': [10.0, 12.0],
            'location': ['Taquara RJ', 'Taquara RJ']
        }
        df = pd.DataFrame(data)
        
        csv_path = tmp_path / "test_weather.csv"
        df.to_csv(csv_path, index=False)
        return str(csv_path)
    
    def test_loader_initialization(self, loader):
        """Test that loader initializes with correct config"""
        assert loader.account == 'test_account'
        assert loader.user == 'test_user'
        assert loader.password == 'test_password'
        assert loader.warehouse == 'TEST_WH'
        assert loader.database == 'TEST_DB'
        assert loader.schema == 'TEST_SCHEMA'
        assert loader.connection is None
    
    @patch('include.database.snowflake_loader.snowflake.connector.connect')
    def test_connect(self, mock_connect, loader):
        """Test Snowflake connection"""
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        
        result = loader.connect()
        
        # Verify connection was called with correct parameters
        mock_connect.assert_called_once_with(
            account='test_account',
            user='test_user',
            password='test_password',
            warehouse='TEST_WH',
            database='TEST_DB',
            schema='TEST_SCHEMA'
        )
        
        assert loader.connection == mock_connection
        assert result == mock_connection
    
    @patch('include.database.snowflake_loader.snowflake.connector.connect')
    def test_create_table_if_not_exists(self, mock_connect, loader):
        """Test table creation"""
        mock_connection = Mock()
        mock_cursor = Mock()
        mock_connection.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_connection
        
        loader.connect()
        loader.create_table_if_not_exists()
        
        # Verify cursor was used
        mock_cursor.execute.assert_called_once()
        
        # Verify CREATE TABLE statement
        call_args = mock_cursor.execute.call_args[0][0]
        assert 'CREATE TABLE IF NOT EXISTS' in call_args
        assert 'TAQUARA_HOURLY' in call_args
        assert 'TIMESTAMP' in call_args
        assert 'TEMPERATURE_C' in call_args
    
    @patch('include.database.snowflake_loader.snowflake.connector.connect')
    def test_load_from_csv(self, mock_connect, loader, sample_csv):
        """Test loading data from CSV"""
        mock_connection = Mock()
        mock_cursor = Mock()
        mock_connection.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_connection
        
        loader.connect()
        rows_inserted = loader.load_from_csv(sample_csv)
        
        # Verify rows were inserted
        assert rows_inserted == 2
        
        # Verify commit was called
        mock_connection.commit.assert_called_once()
        
        # Verify cursor was closed
        mock_cursor.close.assert_called_once()
    
    @patch('include.database.snowflake_loader.snowflake.connector.connect')
    def test_get_latest_records(self, mock_connect, loader):
        """Test fetching latest records"""
        mock_connection = Mock()
        mock_cursor = Mock()
        
        # Mock cursor description and data
        mock_cursor.description = [
            ('TIMESTAMP',), ('TEMPERATURE_C',), ('HUMIDITY_PCT',)
        ]
        mock_cursor.fetchall.return_value = [
            ('2024-01-01 12:00:00', 25.5, 70.0),
            ('2024-01-01 11:00:00', 24.8, 72.0)
        ]
        
        mock_connection.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_connection
        
        loader.connect()
        df = loader.get_latest_records(limit=2)
        
        # Verify query was executed
        mock_cursor.execute.assert_called()
        
        # Verify DataFrame structure
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert 'TIMESTAMP' in df.columns
        assert 'TEMPERATURE_C' in df.columns
    
    @patch('include.database.snowflake_loader.snowflake.connector.connect')
    def test_close_connection(self, mock_connect, loader):
        """Test closing connection"""
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        
        loader.connect()
        loader.close()
        
        # Verify connection was closed
        mock_connection.close.assert_called_once()
    
    def test_load_csv_file_not_found(self, loader):
        """Test loading from non-existent CSV"""
        with patch.object(loader, 'connect'):
            with pytest.raises(FileNotFoundError):
                loader.load_from_csv('non_existent.csv')


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])