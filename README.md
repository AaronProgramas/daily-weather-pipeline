# 🌤️ Taquara Weather Data Pipeline

An automated daily weather data collection pipeline for Taquara, Rio de Janeiro, Brazil. Built with Apache Airflow, this pipeline fetches hourly weather forecasts, stores them in Snowflake, and sends daily email notifications with weather summaries.

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

## ✨ Features

- **Automated Data Collection**: Fetches hourly weather data from Open-Meteo API
- **Cloud Storage**: Stores data in Snowflake data warehouse
- **Email Notifications**: Sends beautiful HTML email reports daily
- **Weather Forecasts**: Provides daily weather summaries and predictions
- **Error Handling**: Automatic retries and error notifications
- **Comprehensive Testing**: Full unit test coverage
- **Docker Support**: Easy deployment with Docker Compose

## 🏗️ Architecture

```
┌─────────────────┐
│  Open-Meteo API │
└────────┬────────┘
         │ Fetch hourly data
         ▼
┌─────────────────┐
│  Weather Data   │
│  (CSV Storage)  │
└────────┬────────┘
         │ Load
         ▼
┌─────────────────┐      ┌──────────────────┐
│   Snowflake     │──────▶│ Email Service    │
│   Database      │      │ (Daily Summary)  │
└─────────────────┘      └──────────────────┘
```

**Flow:**
1. Airflow DAG triggers daily at 8 AM
2. Fetch weather data from Open-Meteo API
3. Save data to CSV (organized by date)
4. Load data into Snowflake table
5. Send email notification with summary

## 📦 Prerequisites

- Python 3.11 or 3.12
- Snowflake account (free trial available)
- Email account with SMTP access (Gmail, Outlook, etc.)
- Docker & Docker Compose (optional, for containerized deployment)

## 🚀 Installation

### Option 1: Local Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd ANDINAAIRFLOW

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize Airflow database
airflow db init

# Create admin user
airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@example.com \
    --password admin
```

### Option 2: Docker Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd ANDINAAIRFLOW

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f
```

## ⚙️ Configuration

### 1. Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit with your credentials
nano .env
```

**Required configurations:**

**Snowflake:**
- Get your account identifier from Snowflake UI (Admin > Accounts)
- Create a dedicated warehouse and database for weather data
- Use strong password

**Email (Gmail example):**
1. Enable 2-factor authentication
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Use the 16-character App Password (not your regular password)

### 2. Snowflake Setup

```bash
# Run the schema script in Snowflake
# Copy contents of config/snowflake_schema.sql
# Execute in Snowflake worksheet
```

Or manually:

```sql
CREATE DATABASE WEATHER_DB;
USE DATABASE WEATHER_DB;
CREATE SCHEMA PUBLIC;

-- Table will be auto-created by the pipeline
-- But you can create it manually using the schema file
```

### 3. Airflow Variables (Optional)

Import variables via Airflow UI:
1. Go to Admin → Variables
2. Click "Choose File"
3. Select `config/airflow_variables.json`
4. Update with your values
5. Click "Import Variables"

## 💻 Usage

### Start Airflow

**Local:**
```bash
# Terminal 1 - Webserver
airflow webserver -p 8080

# Terminal 2 - Scheduler
airflow scheduler
```

**Docker:**
```bash
docker-compose up -d
```

### Access Airflow UI

1. Open browser: http://localhost:8080
2. Login (admin/admin)
3. Find DAG: `taquara_weather_pipeline`
4. Toggle ON to enable
5. Click "Trigger DAG" to run manually

### View Results

**Check Data:**
```sql
-- In Snowflake
SELECT * FROM WEATHER_DB.PUBLIC.TAQUARA_HOURLY
ORDER BY TIMESTAMP DESC
LIMIT 10;

-- Daily summary
SELECT * FROM WEATHER_DB.PUBLIC.TAQUARA_DAILY
ORDER BY DATE DESC;
```

**Check Email:**
- Wait for pipeline execution
- Check your inbox for weather summary email

## 🧪 Testing

### Run All Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=include --cov-report=html

# Run specific test file
pytest tests/test_weather_fetcher.py -v
```

### Test Individual Modules

```bash
# Test weather fetcher
cd include/weather
python fetcher.py

# Test Snowflake loader
cd ../database
python snowflake_loader.py

# Test email service
cd ../notifications
python email_service.py
```

## 📁 Project Structure

```
ANDINAAIRFLOW/
├── dags/
│   └── weather_taquara_dag.py       # Main Airflow DAG
├── include/
│   ├── weather/
│   │   ├── __init__.py
│   │   └── fetcher.py               # Weather API client
│   ├── database/
│   │   ├── __init__.py
│   │   └── snowflake_loader.py      # Snowflake operations
│   └── notifications/
│       ├── __init__.py
│       └── email_service.py         # Email service
├── config/
│   ├── airflow_variables.json       # Airflow variables
│   └── snowflake_schema.sql         # Database schema
├── tests/
│   ├── __init__.py
│   ├── test_weather_fetcher.py
│   ├── test_snowflake_loader.py
│   └── test_email_service.py
├── data/                            # Generated CSV files
├── .env.example                     # Environment template
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## 🔧 Troubleshooting

### Common Issues

**1. Import errors in Airflow**
```bash
# Make sure PYTHONPATH includes project root
export PYTHONPATH="${PYTHONPATH}:/usr/local/airflow"
```

**2. Snowflake connection timeout**
```bash
# Check firewall settings
# Verify account identifier format: account.region
# Test connection manually first
```

**3. Email not sending**
```bash
# For Gmail, ensure:
# - 2FA is enabled
# - Using App Password (not regular password)
# - "Less secure app access" is NOT needed with App Passwords
```

**4. DAG not appearing in UI**
```bash
# Check for syntax errors
python dags/weather_taquara_dag.py

# Restart scheduler
docker-compose restart airflow-scheduler
```

**5. Permission errors with data folder**
```bash
# Fix permissions
chmod -R 755 data/
```

### Debug Mode

Enable debug logging in DAG:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Check Logs

```bash
# Docker
docker-compose logs -f airflow-scheduler

# Local
tail -f logs/scheduler/latest/*.log
```

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install pytest pytest-cov black flake8

# Run linter
flake8 include/ tests/

# Format code
black include/ tests/

# Run tests
pytest tests/ -v
```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Weather data provided by [Open-Meteo](https://open-meteo.com/)
- Built with [Apache Airflow](https://airflow.apache.org/)
- Data storage by [Snowflake](https://www.snowflake.com/)

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

**Made with ❤️ for Taquara, Rio de Janeiro** 🇧🇷