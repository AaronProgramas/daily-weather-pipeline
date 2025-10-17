"""
DAG: Taquara Weather Data Pipeline
Fetches weather data, loads to Snowflake, and sends daily notifications
"""
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup
from dotenv import load_dotenv

load_dotenv()

# Project paths - use environment variable or fallback to hardcoded path
import os
BASE_DIR = Path(os.getenv('AIRFLOW_HOME', '/home/trapson/Desktop/Programas/Dados/AndinaAirflow'))
DATA_DIR = BASE_DIR / "data"

# Default args
default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

def fetch_weather_data(**context):
    """Fetch weather data from Open-Meteo API for Taquara, RJ"""
    import requests
    import pandas as pd
    from datetime import datetime
    
    # Taquara coordinates
    LAT = -22.94
    LON = -43.36
    
    # Fetch from Open-Meteo API (free, no auth required)
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={LAT}&longitude={LON}"
        f"&hourly=temperature_2m,relative_humidity_2m,precipitation"
        f"&timezone=America/Sao_Paulo"
        f"&forecast_days=1"
    )
    
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    data = response.json()
    
    # Parse response
    hourly = data['hourly']
    df = pd.DataFrame({
        'timestamp': pd.to_datetime(hourly['time']),
        'temperature_c': hourly['temperature_2m'],
        'humidity_pct': hourly['relative_humidity_2m'],
        'precipitation_mm': hourly['precipitation'],
        'location': 'Taquara RJ'
    })
    
    # Save to CSV
    exec_date = context['ds']
    output_dir = DATA_DIR / exec_date
    output_dir.mkdir(parents=True, exist_ok=True)
    
    csv_path = output_dir / "taquara_weather.csv"
    df.to_csv(csv_path, index=False)
    
    print(f"✓ Saved {len(df)} weather records to {csv_path}")
    
    # Push filepath to XCom for next task
    context['ti'].xcom_push(key='csv_path', value=str(csv_path))
    return str(csv_path)


def load_to_snowflake(**context):
    """Load CSV data to Snowflake"""
    import pandas as pd
    import snowflake.connector
    import os
    
    # Get CSV path from previous task
    csv_path = context['ti'].xcom_pull(task_ids='fetch_weather', key='csv_path')
    
    # Read CSV
    df = pd.read_csv(csv_path)
    
    # Connect to Snowflake
    conn = snowflake.connector.connect(
        account=os.getenv('SNOWFLAKE_ACCOUNT'),
        user=os.getenv('SNOWFLAKE_USER'),
        password=os.getenv('SNOWFLAKE_PASSWORD'),
        warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
        database=os.getenv('SNOWFLAKE_DATABASE'),
        schema=os.getenv('SNOWFLAKE_SCHEMA')
    )
    
    cursor = conn.cursor()
    
    # Create table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS TAQUARA_HOURLY (
            TIMESTAMP TIMESTAMP_NTZ,
            TEMPERATURE_C DOUBLE,
            HUMIDITY_PCT DOUBLE,
            PRECIPITATION_MM DOUBLE,
            LOCATION STRING,
            LOADED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        )
    """)
    
    # Insert data
    insert_query = """
        INSERT INTO TAQUARA_HOURLY 
        (TIMESTAMP, TEMPERATURE_C, HUMIDITY_PCT, PRECIPITATION_MM, LOCATION)
        VALUES (%s, %s, %s, %s, %s)
    """
    
    rows_inserted = 0
    for _, row in df.iterrows():
        cursor.execute(insert_query, (
            row['timestamp'],
            row['temperature_c'],
            row['humidity_pct'],
            row['precipitation_mm'],
            row['location']
        ))
        rows_inserted += 1
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print(f"✓ Loaded {rows_inserted} rows to Snowflake")
    
    # Push summary to XCom
    context['ti'].xcom_push(key='rows_inserted', value=rows_inserted)
    return rows_inserted


def send_notification(**context):
    """Send email notification with weather summary"""
    import pandas as pd
    import smtplib
    from email.message import EmailMessage
    import os
    
    # Get data from previous tasks
    csv_path = context['ti'].xcom_pull(task_ids='fetch_weather', key='csv_path')
    rows_inserted = context['ti'].xcom_pull(task_ids='load_to_snowflake', key='rows_inserted')
    exec_date = context['ds']
    
    # Read CSV for summary
    df = pd.read_csv(csv_path)
    
    # Calculate daily summary
    avg_temp = df['temperature_c'].mean()
    max_temp = df['temperature_c'].max()
    min_temp = df['temperature_c'].min()
    total_precip = df['precipitation_mm'].sum()
    avg_humidity = df['humidity_pct'].mean()
    
    # Create email
    msg = EmailMessage()
    msg['Subject'] = f'✓ Taquara Weather Data Loaded - {exec_date}'
    msg['From'] = os.getenv('SMTP_MAIL_FROM')
    msg['To'] = os.getenv('MAIL_TO')
    
    body = f"""
    <html>
    <body style="font-family: Arial, sans-serif;">
        <h2>🌤️ Weather Data Successfully Loaded</h2>
        
        <p><strong>Date:</strong> {exec_date}</p>
        <p><strong>Location:</strong> Taquara, Rio de Janeiro</p>
        <p><strong>Records Loaded:</strong> {rows_inserted} hourly records</p>
        
        <hr>
        
        <h3>📊 Today's Weather Summary</h3>
        <ul>
            <li><strong>Average Temperature:</strong> {avg_temp:.1f}°C</li>
            <li><strong>Min/Max Temperature:</strong> {min_temp:.1f}°C / {max_temp:.1f}°C</li>
            <li><strong>Total Precipitation:</strong> {total_precip:.1f}mm</li>
            <li><strong>Average Humidity:</strong> {avg_humidity:.0f}%</li>
        </ul>
        
        <hr>
        
        <h3>🔮 Today's Forecast</h3>
        <p>
        {'☔ Expect rain today!' if total_precip > 5 else '☀️ Dry day expected.'}
        Temperature will range between {min_temp:.0f}°C and {max_temp:.0f}°C.
        </p>
        
        <p style="color: #666; font-size: 12px; margin-top: 30px;">
        Generated by Airflow on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </p>
    </body>
    </html>
    """
    
    msg.set_content(body, subtype='html')
    
    # Send email
    with smtplib.SMTP(os.getenv('SMTP_HOST'), int(os.getenv('SMTP_PORT', 587))) as server:
        server.starttls()
        server.login(os.getenv('SMTP_USER'), os.getenv('SMTP_PASSWORD'))
        server.send_message(msg)
    
    print(f"✓ Notification sent to {os.getenv('MAIL_TO')}")


# Define DAG
with DAG(
    dag_id='taquara_weather_pipeline',
    default_args=default_args,
    description='Daily weather data pipeline for Taquara, RJ',
    schedule='0 5 * * *',  # Run daily at 5 AM
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['weather', 'taquara', 'snowflake'],
) as dag:
    
    # Task 1: Fetch weather data
    fetch_weather = PythonOperator(
        task_id='fetch_weather',
        python_callable=fetch_weather_data,
    )
    
    # Task 2: Load to Snowflake
    load_to_snowflake = PythonOperator(
        task_id='load_to_snowflake',
        python_callable=load_to_snowflake,
    )
    
    # Task 3: Send notification
    send_notification = PythonOperator(
        task_id='send_notification',
        python_callable=send_notification,
    )
    
    # Set dependencies
    fetch_weather >> load_to_snowflake >> send_notification
