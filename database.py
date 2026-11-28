"""SQLite connection factory for the campus pharmacy project."""
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).with_name('pharmacy.sqlite3')


def connect(database_path=DATABASE_PATH):
    connection = sqlite3.connect(str(database_path), timeout=5)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA foreign_keys = ON')
        return connection
    except Exception:
        connection.close()
        raise
