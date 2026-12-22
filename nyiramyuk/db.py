import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Membuka koneksi MySQL menggunakan konfigurasi .env (default Laragon)."""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "db_nyiramyuk"),
        charset="utf8mb4",
    )


def query_all(sql, params=None):
    """Menjalankan SELECT dan mengembalikan semua baris sebagai list of dict."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def query_one(sql, params=None):
    """Menjalankan SELECT dan mengembalikan satu baris sebagai dict atau None."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def execute(sql, params=None):
    """Menjalankan INSERT/UPDATE/DELETE dan mengembalikan lastrowid."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params or ())
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()

