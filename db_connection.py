# utils/db_connection.py
import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

load_dotenv()

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DATABASE_HOST", "localhost"),
        user=os.getenv("DATABASE_USER", "root"),
        password=os.getenv("DATABASE_PASSWORD", ""),
        database=os.getenv("DATABASE_NAME", "Cricbuzz"),
        auth_plugin='mysql_native_password'
    )

def execute_query(query, params=None):
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(query, params or ())
        conn.commit()
        return cur
    except Error as e:
        print("DB error:", e)
        raise
    finally:
        if conn:
            conn.close()
