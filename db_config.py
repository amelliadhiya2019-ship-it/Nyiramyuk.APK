"""Database configuration and lightweight MySQL/MariaDB connection helpers."""

import os
from contextlib import contextmanager
import pymysql
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

load_dotenv()


class DBConfig:
    """Database connection settings loaded from environment variables with defaults."""

    HOST = os.getenv("DB_HOST", "127.0.0.1")
    PORT = int(os.getenv("DB_PORT", "3306"))
    USER = os.getenv("DB_USER", "root")
    PASSWORD = os.getenv("DB_PASS", "")
    NAME = os.getenv("DB_NAME", "nyiramyuk_db")
    CHARSET = "utf8mb4"


def get_connection():
    """Create and return a new PyMySQL connection using DictCursor."""
    return pymysql.connect(
        host=DBConfig.HOST,
        port=DBConfig.PORT,
        user=DBConfig.USER,
        password=DBConfig.PASSWORD,
        database=DBConfig.NAME,
        charset=DBConfig.CHARSET,
        cursorclass=DictCursor,
        autocommit=False,
    )


@contextmanager
def db_cursor(commit=False):
    """Context manager yielding a DictCursor and managing commit/rollback/close."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
