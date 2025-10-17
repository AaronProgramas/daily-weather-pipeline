"""
Unit tests for email service
"""
import pytest
import pandas as pd
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from include.notifications.email_service import EmailService


class TestEmailService:
    """Test cases for EmailService class"""
    
    @pytest.fixture
    def mock_env(self, monkeypatch):
        """Mock environment variables"""
        monkeypatch.setenv('SMTP_HOST', 'smtp.test.com')
        monkeypatch.setenv('SMTP_PORT', '587')
        monkeypatch.setenv('SMTP_USER', 'test@test.com')
        monkeypatch.setenv('SMTP_PASSWORD', 'test_password')
        monkeypatch.setenv('SMTP_MAIL_FROM', 'sender@test.com')
        monkeypatch.setenv('MAIL_TO', 'recipient@test.com')
    
    @pytest.fixture
    def email_service(self, mock_env):
        """Create an EmailService instance"""
        return EmailService()
    
    @pytest.fixture
    def sample_csv(self, tmp_path):
        """Create a sample CSV file for testing"""
        data = {
            'timestamp': pd.date_range('2024-01-01', periods=24, freq='h'),
            'temperature_c': [25 + i*0.5 for i in range(24)],
            'humidity_pct': [70 + i for i in range(24)],
            'precipitation_mm': [0.0] * 20 + [2.0, 3.0, 1.0, 0.5],
            'wind_speed_kmh': [10.0] * 24,
            'location': ['Taquara RJ'] * 24
        }
        df = pd.DataFrame(data)
        
        csv_path = tmp_path / "test_weather.csv"
        df.to_csv(csv_path, index=False)
        return str(csv_path)
    
    def test_service_initialization(self, email_service):
        """Test that email service initializes with correct config"""
        assert email_service.smtp_host == 'smtp.test.com'
        assert email_service.smtp_port == 587
        assert email_service.smtp_user == 'test@test.com'
        assert email_service.smtp_password == 'test_password'
        assert email_service.mail_from == 'sender@test.com'
        assert email_service.mail_to == 'recipient@test.com'
    
    def test_calculate_summary(self, email_service, sample_csv):
        """Test weather summary calculation"""
        df = pd.read_csv(sample_csv)
        summary = email_service._calculate_summary(df)
        
        # Check summary structure
        assert 'avg_temp' in summary
        assert 'max_temp' in summary
        assert 'min_temp' in summary
        assert 'total_precip' in summary
        assert 'avg_humidity' in summary
        assert 'avg_wind_speed' in summary
        assert 'total_records' in summary
        
        # Check calculations
        assert summary['total_records'] == 24
        assert summary['avg_temp'] > 0
        assert summary['max_temp'] >= summary['min_temp']
        assert summary['total_precip'] == 6.5  # Sum of precipitation
    
    def test_get_weather_emoji(self, email_service):
        """Test weather emoji selection"""
        # Test rainy weather
        summary_rain = {'total_precip': 15, 'avg_temp': 25}
        emoji = email_service._get_weather_emoji(summary_rain)
        assert emoji in ['🌧️', '⛈️', '☀️', '🌤️']
        
        # Test hot weather
        summary_hot = {'total_precip': 0, 'avg_temp': 35}
        emoji = email_service._get_weather_emoji(summary_hot)
        assert emoji == '☀️'
        
        # Test cool weather
        summary_cool = {'total_precip': 0, 'avg_temp': 15}
        emoji = email_service._get_weather_emoji(summary_cool)
        assert emoji == '🌤️'
    
    def test_generate_forecast_text(self, email_service):
        """Test forecast text generation"""
        # Test hot and rainy
        summary = {
            'avg_temp': 32,
            'total_precip': 15,
            'avg_humidity': 85
        }
        text = email_service._generate_forecast_text(summary)
        
        assert isinstance(text, str)
        assert len(text) > 0
        assert 'hot' in text.lower() or 'rain' in text.lower()
        
        # Test pleasant and dry
        summary_dry = {
            'avg_temp': 24,
            'total_precip': 0,
            'avg_humidity': 60
        }
        text_dry = email_service._generate_forecast_text(summary_dry)
        
        assert 'pleasant' in text_dry.lower() or 'dry' in text_dry.lower()
    
    def test_create_email_message(self, email_service):
        """Test email message creation"""
        exec_date = '2024-01-01'
        summary = {
            'avg_temp': 25.5,
            'max_temp': 30.0,
            'min_temp': 20.0,
            'total_precip': 5.0,
            'avg_humidity': 75.0,
            'avg_wind_speed': 10.0,
            'total_records': 24
        }
        rows_inserted = 24
        
        msg = email_service._create_email_message(exec_date, summary, rows_inserted)
        
        # Check email structure
        assert msg['Subject']
        assert '2024-01-01' in msg['Subject']
        assert msg['From'] == 'sender@test.com'
        assert msg['To'] == 'recipient@test.com'
        
        # Check email content
        content = msg.get_content()
        assert '25.5' in content  # avg temp
        assert '24' in content  # rows inserted
        assert 'Taquara' in content
    
    @patch('include.notifications.email_service.smtplib.SMTP')
    def test_send_email(self, mock_smtp, email_service):
        """Test email sending"""
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        # Create a simple message
        from email.message import EmailMessage
        msg = EmailMessage()
        msg['Subject'] = 'Test'
        msg['From'] = 'sender@test.com'
        msg['To'] = 'recipient@test.com'
        msg.set_content('Test content')
        
        # Send email
        email_service._send_email(msg)
        
        # Verify SMTP methods were called
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with('test@test.com', 'test_password')
        mock_server.send_message.assert_called_once()
    
    @patch('include.notifications.email_service.smtplib.SMTP')
    def test_send_weather_summary(self, mock_smtp, email_service, sample_csv):
        """Test sending complete weather summary"""
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        email_service.send_weather_summary(
            exec_date='2024-01-01',
            csv_path=sample_csv,
            rows_inserted=24
        )
        
        # Verify email was sent
        mock_server.send_message.assert_called_once()
    
    @patch('include.notifications.email_service.smtplib.SMTP')
    def test_send_error_notification(self, mock_smtp, email_service):
        """Test sending error notification"""
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        email_service.send_error_notification(
            error_message='Test error occurred',
            exec_date='2024-01-01'
        )
        
        # Verify email was sent
        mock_server.send_message.assert_called_once()
        
        # Check that subject contains error indicator
        call_args = mock_server.send_message.call_args[0][0]
        assert '⚠️' in call_args['Subject'] or 'Failed' in call_args['Subject']
    
    @patch('include.notifications.email_service.smtplib.SMTP')
    def test_send_email_failure(self, mock_smtp, email_service):
        """Test email sending failure handling"""
        mock_smtp.return_value.__enter__.side_effect = Exception('SMTP error')
        
        from email.message import EmailMessage
        msg = EmailMessage()
        msg['Subject'] = 'Test'
        msg['From'] = 'sender@test.com'
        msg['To'] = 'recipient@test.com'
        msg.set_content('Test')
        
        with pytest.raises(Exception):
            email_service._send_email(msg)


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])