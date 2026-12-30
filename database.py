"""Small SQLite repository. Each operation opens and closes its own connection."""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class ContentStore:
    def __init__(self, path=None):
        self.path = Path(path or os.getenv("SOCIAL_CONTENT_DB", Path(__file__).parent / "data" / "content.db"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL, details TEXT NOT NULL, payload TEXT NOT NULL,
                mode TEXT NOT NULL, saved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
            )""")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, kind, details, payload, mode):
        with self.connection() as db:
            cursor = db.execute("INSERT INTO content (kind, details, payload, mode) VALUES (?, ?, ?, ?)",
                                (kind, json.dumps(details, ensure_ascii=False), json.dumps(payload, ensure_ascii=False), mode))
            return cursor.lastrowid

    def list(self, saved_only=False, limit=100):
        with self.connection() as db:
            rows = db.execute("SELECT * FROM content " + ("WHERE saved = 1 " if saved_only else "") +
                              "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [self._decode(row) for row in rows]

    def get(self, item_id):
        with self.connection() as db:
            row = db.execute("SELECT * FROM content WHERE id = ?", (item_id,)).fetchone()
        return self._decode(row) if row else None

    @staticmethod
    def _decode(row):
        item = dict(row)
        item["details"] = json.loads(item["details"])
        item["payload"] = json.loads(item["payload"])
        return item

    def save(self, item_id):
        with self.connection() as db:
            return db.execute("UPDATE content SET saved = 1 WHERE id = ?", (item_id,)).rowcount > 0

    def delete(self, item_id):
        with self.connection() as db:
            return db.execute("DELETE FROM content WHERE id = ?", (item_id,)).rowcount > 0

    def counts(self):
        with self.connection() as db:
            row = db.execute("SELECT COUNT(*) AS total, COALESCE(SUM(saved), 0) AS saved FROM content").fetchone()
        return dict(row)
