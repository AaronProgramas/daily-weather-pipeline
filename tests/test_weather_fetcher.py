"""
Unit tests for weather fetcher
"""
import pytest
import pandas as pd
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from include.weather.fetcher import WeatherFetcher


class TestWeatherFetcher:
    """Test cases for WeatherFetcher class"""
    
    @pytest.fixture
    def fetcher(self):
        """Create a WeatherFetcher instance"""
        return WeatherFetcher()
    
    def test_fetcher_initialization(self, fetcher):
        """Test that fetcher initializes with correct coordinates"""
        assert fetcher.lat == -22.94
        assert fetcher.lon == -43.36
        assert "open-meteo.com" in fetcher.base_url
    
    def test_fetch_hourly_forecast(self, fetcher):
        """Test fetching hourly forecast data"""
        df = fetcher.fetch_hourly_forecast(forecast_days=1)
        
        # Check DataFrame structure
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 24  # 24 hours for 1 day
        
        # Check required columns
        required_columns = [
            'timestamp', 'temperature_c', 'humidity_pct', 
            'precipitation_mm', 'wind_speed_kmh', 'location'
        ]
        for col in required_columns:
            assert col in df.columns
        
        # Check data types
        assert pd.api.types.is_datetime64_any_dtype(df['timestamp'])
        assert pd.api.types.is_numeric_dtype(df['temperature_c'])
        assert pd.api.types.is_numeric_dtype(df['humidity_pct'])
        
        # Check location
        assert all(df['location'] == 'Taquara RJ')
    
    def test_get_current_weather(self, fetcher):
        """Test fetching current weather"""
        current = fetcher.get_current_weather()
        
        # Check dictionary structure
        assert isinstance(current, dict)
        
        required_keys = [
            'timestamp', 'temperature_c', 'humidity_pct',
            'precipitation_mm', 'wind_speed_kmh', 'location'
        ]
        for key in required_keys:
            assert key in current
        
        # Check data validity
        assert -50 < current['temperature_c'] < 60  # Reasonable temp range
        assert 0 <= current['humidity_pct'] <= 100
        assert current['location'] == 'Taquara RJ'
    
    def test_save_to_csv(self, fetcher, tmp_path):
        """Test saving data to CSV"""
        df = fetcher.fetch_hourly_forecast(forecast_days=1)
        
        # Save to temporary path
        csv_path = tmp_path / "test_weather.csv"
        fetcher.save_to_csv(df, str(csv_path))
        
        # Verify file exists
        assert csv_path.exists()
        
        # Verify file content
        loaded_df = pd.read_csv(csv_path)
        assert len(loaded_df) == len(df)
        assert list(loaded_df.columns) == list(df.columns)
    
    def test_multiple_forecast_days(self, fetcher):
        """Test fetching multiple days forecast"""
        df = fetcher.fetch_hourly_forecast(forecast_days=3)
        
        assert len(df) == 72  # 24 hours * 3 days
        
        # Check date range
        dates = df['timestamp'].dt.date.unique()
        assert len(dates) == 3


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])