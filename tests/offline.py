"""Test-only SQL adapter for temporary SQLite files. Never accesses Supabase."""
import sqlite3
from pathlib import Path
from contextlib import contextmanager


def initialize(path):
    schema = Path(__file__).with_name("offline.sql").read_text(encoding="utf8")
    with sqlite3.connect(path) as db:
        db.executescript(schema)


class Adapter:
    def __init__(self, db):
        self.db = db

    def execute(self, query, args=()):
        query = query.replace("%s","?").replace(" FOR UPDATE","").replace("ORDER BY seq","ORDER BY rowid")
        return self.db.execute(query, args)

    def executemany(self, query, rows):
        return self.db.executemany(query.replace("%s","?"), rows)


@contextmanager
def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield Adapter(db)
    finally:
        db.close()
