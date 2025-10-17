# 🚀 Quick Start Guide

Get your Taquara Weather Pipeline up and running in 10 minutes!

## ⚡ Fast Setup (Linux/Mac)

```bash
# 1. Clone and enter directory
cd ANDINAAIRFLOW

# 2. Make setup script executable
chmod +x setup.sh

# 3. Run setup
./setup.sh

# 4. Configure credentials
nano .env
# Add your Snowflake and email credentials

# 5. Start Airflow
# Terminal 1
source venv/bin/activate
airflow webserver -p 8080

# Terminal 2 (new terminal)
cd ANDINAAIRFLOW
source venv/bin/activate
airflow scheduler
```

## 🖥️ Windows Setup

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Initialize Airflow
set AIRFLOW_HOME=%cd%
airflow db init

# 4. Create admin user
airflow users create ^
    --username admin ^
    --firstname Admin ^
    --lastname User ^
    --role Admin ^
    --email admin@example.com ^
    --password admin

# 5. Configure .env
copy .env.example .env
notepad .env
# Add your credentials

# 6. Start Airflow
# Terminal 1
airflow webserver -p 8080

# Terminal 2
airflow scheduler
```

## 📧 Gmail Setup (5 minutes)

### Enable App Password

1. Go to https://myaccount.google.com
2. Click **Security**
3. Enable **2-Step Verification** (if not enabled)
4. Search for **App passwords**
5. Select app: **Mail**
6. Select device: **Other** (type "Airflow")
7. Click **Generate**
8. Copy the 16-character password
9. Use this in your `.env` file:

```bash
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=abcd efgh ijkl mnop  # Use spaces or not - both work
MAIL_TO=your_email@gmail.com
```

## ❄️ Snowflake Setup (5 minutes)

### Free Trial

1. Go to https://signup.snowflake.com
2. Sign up (30-day free trial, no credit card)
3. Choose **Standard** edition
4. Select your region (closest to Brazil: **AWS - São Paulo**)

### Get Credentials

After signup, note down:

```bash
# Account format: XXXXXXXX-XXXXXXXX
# Find it in: Admin → Accounts → Account Locator
SNOWFLAKE_ACCOUNT=abc12345.sa-east-1.aws

SNOWFLAKE_USER=your_username
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=WEATHER_DB
SNOWFLAKE_SCHEMA=PUBLIC
```

### Create Database

```sql
-- Run in Snowflake worksheet
CREATE DATABASE WEATHER_DB;
USE DATABASE WEATHER_DB;
CREATE SCHEMA PUBLIC;

-- The table will be created automatically by the pipeline
-- Or manually run: config/snowflake_schema.sql
```

## ✅ Verify Installation

### 1. Test Weather Fetcher

```bash
source venv/bin/activate
cd include/weather
python fetcher.py
```

Expected output:
```
   timestamp  temperature_c  humidity_pct  ...
0  2024-01-01 00:00:00      25.5            70  ...
✓ Fetched 24 hourly records
```

### 2. Run Tests

```bash
pytest tests/ -v
```

Expected: All tests pass (or skip if .env not configured)

### 3. Access Airflow UI

1. Open: http://localhost:8080
2. Login: `admin` / `admin`
3. Find: `taquara_weather_pipeline`
4. Toggle: **ON**
5. Click: **Trigger DAG** ▶️

### 4. Check Execution

Wait 2-3 minutes, then:
- DAG should show **Success** ✅
- Check your email for weather summary
- Verify data in Snowflake:

```sql
SELECT * FROM WEATHER_DB.PUBLIC.TAQUARA_HOURLY
ORDER BY TIMESTAMP DESC
LIMIT 10;
```

## 🐳 Docker Quick Start

Prefer Docker? Use this instead:

```bash
# 1. Configure environment
cp .env.example .env
nano .env  # Add your credentials

# 2. Start everything
docker-compose up -d

# 3. Wait 30 seconds for initialization
sleep 30

# 4. Access Airflow
# Open: http://localhost:8080
# Login: admin / admin
```

## 🔧 Common Issues

### Issue: "No module named 'include'"

**Fix:**
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

### Issue: "DAG not showing up"

**Fix:**
```bash
# Check for syntax errors
python dags/weather_taquara_dag.py

# Restart scheduler
# Press Ctrl+C in scheduler terminal
airflow scheduler
```

### Issue: "Snowflake connection failed"

**Fix:**
1. Check account format: `account.region.provider`
2. Test connection manually:
```python
import snowflake.connector
conn = snowflake.connector.connect(
    account='your_account',
    user='your_user',
    password='your_password'
)
print("✓ Connected!")
```

### Issue: "Email not sending"

**Fix for Gmail:**
1. Use App Password (not regular password)
2. Format in .env: `SMTP_PASSWORD=abcdefghijklmnop` (16 chars, spaces optional)
3. Test manually:
```python
from include.notifications.email_service import EmailService
from dotenv import load_dotenv
load_dotenv()

service = EmailService()
print(f"Config: {service.smtp_host}:{service.smtp_port}")
```

## 📱 What to Expect

### First Run
- Takes 2-3 minutes
- Fetches 24 hours of weather data
- Saves to `data/YYYY-MM-DD/taquara_weather.csv`
- Loads data to Snowflake
- Sends email with summary

### Email Sample
```
Subject: ✓ Taquara Weather Data - 2024-01-15

🌤️ Taquara Weather Report
Daily Weather Data Pipeline

Date: 2024-01-15
Location: Taquara, Rio de Janeiro, Brazil
✓ Successfully loaded 24 hourly records to Snowflake

📊 Today's Weather Statistics
🌡️ Temperature: 26.3°C (avg) | 22.1°C - 31.5°C
💧 Humidity: 75%
🌧️ Precipitation: 2.3mm
💨 Wind Speed: 12.4 km/h (avg)

🔮 Today's Forecast Summary
Temperature will be pleasant today. 🌦️ Light rain 
possible - bring an umbrella just in case.
```

## 🎯 Next Steps

1. **Customize schedule**: Edit `schedule='0 8 * * *'` in DAG
2. **Add more locations**: Modify coordinates in fetcher
3. **Extend data**: Add more weather parameters
4. **Create dashboards**: Use Snowflake + Tableau/PowerBI
5. **Set up alerts**: Add temperature/rain thresholds

## 📚 More Information

- Full documentation: [README.md](README.md)
- Troubleshooting: [README.md#troubleshooting](README.md#troubleshooting)
- Project structure: [README.md#project-structure](README.md#project-structure)

## 🆘 Need Help?

- Check Airflow logs: `logs/scheduler/latest/*.log`
- Run in debug mode: Add `print()` statements in DAG
- Test components individually (see "Verify Installation" above)
- Open an issue on GitHub

---

**Ready? Let's go! 🚀**

```bash
./setup.sh && source venv/bin/activate && airflow webserver -p 8080
```