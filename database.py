import mysql.connector
from mysql.connector import Error
import os
import pandas as pd


DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'db'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'vehiclepass'),
    'database': os.getenv('DB_NAME', 'vehicle_db'),
    'port': os.getenv('DB_PORT', 3306)
}

def get_db_connection():
    """Create and return a database connection"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        raise

def execute_query(query, params=None, many=False):
    """Execute a SQL query (CREATE, INSERT, UPDATE, DELETE)"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if many:
            cursor.executemany(query, params)
        elif params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
            
        conn.commit()
        return cursor.rowcount
    except Error as e:
        print(f"Error executing query: {e}")
        if conn:
            conn.rollback()
        raise
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

def fetch_data(query, params=None):
    """Fetch data from the database (SELECT queries)"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
            
        return pd.DataFrame(cursor.fetchall())
    except Error as e:
        print(f"Error fetching data: {e}")
        raise
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()