"""
Snowflake database loader for weather data
"""
import os
import pandas as pd
import snowflake.connector
from typing import Optional


class SnowflakeLoader:
    """Handles loading data to Snowflake database"""
    
    def __init__(self):
        """Initialize Snowflake connection with environment variables"""
        self.account = os.getenv('SNOWFLAKE_ACCOUNT')
        self.user = os.getenv('SNOWFLAKE_USER')
        self.password = os.getenv('SNOWFLAKE_PASSWORD')
        self.warehouse = os.getenv('SNOWFLAKE_WAREHOUSE')
        self.database = os.getenv('SNOWFLAKE_DATABASE')
        self.schema = os.getenv('SNOWFLAKE_SCHEMA')
        self.connection = None
    
    def connect(self):
        """Establish connection to Snowflake"""
        self.connection = snowflake.connector.connect(
            account=self.account,
            user=self.user,
            password=self.password,
            warehouse=self.warehouse,
            database=self.database,
            schema=self.schema
        )
        
        # Explicitly set the database and schema context
        cursor = self.connection.cursor()
        cursor.execute(f"USE DATABASE {self.database}")
        cursor.execute(f"USE SCHEMA {self.schema}")
        cursor.close()
        
        print("✓ Connected to Snowflake")
        return self.connection
    
    def create_table_if_not_exists(self):
        """Create weather table if it doesn't exist"""
        if not self.connection:
            self.connect()
        
        cursor = self.connection.cursor()
        
        create_table_query = """
        CREATE TABLE IF NOT EXISTS TAQUARA_HOURLY (
            TIMESTAMP TIMESTAMP_NTZ,
            TEMPERATURE_C FLOAT,
            HUMIDITY_PCT FLOAT,
            PRECIPITATION_MM FLOAT,
            WIND_SPEED_KMH FLOAT,
            LOCATION VARCHAR(100),
            LOADED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
            PRIMARY KEY (TIMESTAMP, LOCATION)
        )
        """
        
        cursor.execute(create_table_query)
        cursor.close()
        print("✓ Table TAQUARA_HOURLY ready")
    
    def load_from_csv(self, csv_path: str) -> int:
        """
        Load data from CSV to Snowflake
        
        Args:
            csv_path: Path to CSV file
            
        Returns:
            Number of rows inserted
        """
        if not self.connection:
            self.connect()
        
        # Ensure table exists
        self.create_table_if_not_exists()
        
        # Read CSV
        df = pd.read_csv(csv_path)
        
        # Insert data
        cursor = self.connection.cursor()
        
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
                row.get('wind_speed_kmh', 0),
                row['location']
            ))
            rows_inserted += 1
        
        self.connection.commit()
        cursor.close()
        
        print(f"✓ Loaded {rows_inserted} rows to Snowflake")
        return rows_inserted
    
    def get_latest_records(self, limit: int = 10) -> pd.DataFrame:
        """
        Fetch latest records from Snowflake
        
        Args:
            limit: Number of records to fetch
            
        Returns:
            DataFrame with latest records
        """
        if not self.connection:
            self.connect()
        
        query = f"""
        SELECT * FROM TAQUARA_HOURLY
        ORDER BY TIMESTAMP DESC
        LIMIT {limit}
        """
        
        cursor = self.connection.cursor()
        cursor.execute(query)
        
        columns = [col[0] for col in cursor.description]
        data = cursor.fetchall()
        
        cursor.close()
        
        return pd.DataFrame(data, columns=columns)
    
    def close(self):
        """Close Snowflake connection"""
        if self.connection:
            self.connection.close()
            print("✓ Snowflake connection closed")


if __name__ == "__main__":
    # Test the loader
    from dotenv import load_dotenv
    load_dotenv()
    
    loader = SnowflakeLoader()
    loader.connect()
    loader.create_table_if_not_exists()
    
    # Get latest records
    df = loader.get_latest_records(5)
    print("\nLatest 5 records:")
    print(df)
    
    loader.close()