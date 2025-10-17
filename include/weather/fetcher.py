"""
Weather data fetcher for Taquara, Rio de Janeiro
Uses Open-Meteo API (free, no authentication required)
"""
import requests
import pandas as pd
from datetime import datetime
from typing import Dict, Optional


class WeatherFetcher:
    """Fetches weather data from Open-Meteo API"""
    
    def __init__(self, latitude: float = -22.94, longitude: float = -43.36):
        """
        Initialize weather fetcher
        
        Args:
            latitude: Latitude coordinate (default: Taquara, RJ)
            longitude: Longitude coordinate (default: Taquara, RJ)
        """
        self.lat = latitude
        self.lon = longitude
        self.base_url = "https://api.open-meteo.com/v1/forecast"
    
    def fetch_hourly_forecast(self, forecast_days: int = 1) -> pd.DataFrame:
        """
        Fetch hourly weather forecast
        
        Args:
            forecast_days: Number of days to forecast (1-16)
            
        Returns:
            DataFrame with hourly weather data
        """
        params = {
            "latitude": self.lat,
            "longitude": self.lon,
            "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
            "timezone": "America/Sao_Paulo",
            "forecast_days": forecast_days
        }
        
        response = requests.get(self.base_url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        hourly = data['hourly']
        
        df = pd.DataFrame({
            'timestamp': pd.to_datetime(hourly['time']),
            'temperature_c': hourly['temperature_2m'],
            'humidity_pct': hourly['relative_humidity_2m'],
            'precipitation_mm': hourly['precipitation'],
            'wind_speed_kmh': hourly['wind_speed_10m'],
            'location': 'Taquara RJ'
        })
        
        return df
    
    def get_current_weather(self) -> Dict:
        """
        Get current weather conditions
        
        Returns:
            Dictionary with current weather data
        """
        params = {
            "latitude": self.lat,
            "longitude": self.lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
            "timezone": "America/Sao_Paulo"
        }
        
        response = requests.get(self.base_url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        current = data['current']
        
        return {
            'timestamp': datetime.fromisoformat(current['time']),
            'temperature_c': current['temperature_2m'],
            'humidity_pct': current['relative_humidity_2m'],
            'precipitation_mm': current['precipitation'],
            'wind_speed_kmh': current['wind_speed_10m'],
            'location': 'Taquara RJ'
        }
    
    def save_to_csv(self, df: pd.DataFrame, filepath: str) -> None:
        """
        Save DataFrame to CSV file
        
        Args:
            df: DataFrame to save
            filepath: Output file path
        """
        df.to_csv(filepath, index=False)
        print(f"✓ Saved {len(df)} records to {filepath}")


if __name__ == "__main__":
    # Test the fetcher
    fetcher = WeatherFetcher()
    df = fetcher.fetch_hourly_forecast()
    print(df.head())
    print(f"\nFetched {len(df)} hourly records")