import sqlite3
from pathlib import Path
from datetime import datetime


class HistoryStore:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                category TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)
        self.connection.commit()

    def add(self, category, message):
        self.connection.execute(
            "INSERT INTO events(created_at, category, message) VALUES (?, ?, ?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), category, message)
        )
        self.connection.commit()

    def recent(self, limit=100):
        return self.connection.execute(
            "SELECT created_at, category, message FROM events ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()

    def count(self, category=None):
        if category:
            return self.connection.execute(
                "SELECT COUNT(*) FROM events WHERE category=?", (category,)
            ).fetchone()[0]
        return self.connection.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def close(self):
        self.connection.close()
