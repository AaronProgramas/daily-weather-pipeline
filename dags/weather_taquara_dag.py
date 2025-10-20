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

# Load environment variables
load_dotenv()

# Project paths - use environment variable or fallback to hardcoded path
import os
BASE_DIR = Path(os.getenv('AIRFLOW_HOME', '/home/trapson/Desktop/Programas/Dados/AndinaAirflow'))
DATA_DIR = BASE_DIR / "data"

# Default arguments for all tasks
default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 1,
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
        f"&hourly=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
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
        'wind_speed_kmh': hourly['wind_speed_10m'],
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
            WIND_SPEED_KMH DOUBLE,
            LOCATION STRING,
            LOADED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        )
    """)
    
    # Insert data using MERGE to avoid duplicates
    insert_query = """
    MERGE INTO TAQUARA_HOURLY t
    USING (
        SELECT 
            %s AS TIMESTAMP,
            %s AS TEMPERATURE_C,
            %s AS HUMIDITY_PCT,
            %s AS PRECIPITATION_MM,
            %s AS WIND_SPEED_KMH,
            %s AS LOCATION
    ) s
    ON t.TIMESTAMP = s.TIMESTAMP AND t.LOCATION = s.LOCATION
    WHEN NOT MATCHED THEN
        INSERT (TIMESTAMP, TEMPERATURE_C, HUMIDITY_PCT, PRECIPITATION_MM, WIND_SPEED_KMH, LOCATION)
        VALUES (s.TIMESTAMP, s.TEMPERATURE_C, s.HUMIDITY_PCT, s.PRECIPITATION_MM, s.WIND_SPEED_KMH, s.LOCATION)
    """
    
    rows_inserted = 0
    for _, row in df.iterrows():
        cursor.execute(insert_query, (
            row['timestamp'],
            row['temperature_c'],
            row['humidity_pct'],
            row['precipitation_mm'],
            row['wind_speed_kmh'],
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
    """Send email notification with weather summary and charts"""
    import sys
    from pathlib import Path
    
    # Add project root to Python path
    project_root = Path(__file__).parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    from include.notifications.email_service import EmailService
    
    print("🚀 Iniciando envio de notificação com gráficos...")
    
    # Get data from previous tasks
    csv_path = context['ti'].xcom_pull(task_ids='fetch_weather', key='csv_path')
    rows_inserted = context['ti'].xcom_pull(task_ids='load_to_snowflake', key='rows_inserted')
    exec_date = context['ds']
    
    # Use EmailService class
    email_service = EmailService()
    email_service.send_weather_summary(exec_date, csv_path, rows_inserted)
    
    print("✓ Email enviado com sucesso!")


# Define DAG
with DAG(
    dag_id='taquara_weather_pipeline',
    default_args=default_args,
    description='Daily weather data pipeline for Taquara, RJ',
    schedule='0 8 * * *',  # Run daily at 8 AM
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
    load_to_snowflake_task = PythonOperator(
        task_id='load_to_snowflake',
        python_callable=load_to_snowflake,
    )
    
    # Task 3: Send notification
    send_notification_task = PythonOperator(
        task_id='send_notification',
        python_callable=send_notification,
    )
    
    # Set dependencies
    fetch_weather >> load_to_snowflake_task >> send_notification_task