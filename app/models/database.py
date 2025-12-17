"""
Database configuration and connection management
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from typing import Generator
import os


class DatabaseConfig:
    """Database configuration singleton"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 5455)),
            'database': os.getenv('DB_NAME', 'seo_analysis'),
            'user': os.getenv('DB_USER', 'seouser'),
            'password': os.getenv('DB_PASSWORD', 'seopass123')
        }
        self._initialized = True

    @contextmanager
    def get_connection(self) -> Generator:
        """
        Context manager for database connections

        Usage:
            with db_config.get_connection() as conn:
                cur = conn.cursor()
                ...
        """
        conn = None
        try:
            conn = psycopg2.connect(**self.config)
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()

    @contextmanager
    def get_cursor(self, dict_cursor: bool = True) -> Generator:
        """
        Context manager for database cursors

        Args:
            dict_cursor: If True, returns RealDictCursor

        Usage:
            with db_config.get_cursor() as cur:
                cur.execute("SELECT * FROM table")
                results = cur.fetchall()
        """
        with self.get_connection() as conn:
            cursor_factory = RealDictCursor if dict_cursor else None
            cur = conn.cursor(cursor_factory=cursor_factory)
            try:
                yield cur
            finally:
                cur.close()


# Global instance
db_config = DatabaseConfig()
