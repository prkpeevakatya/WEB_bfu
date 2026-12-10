import os
import sqlite3
from pathlib import Path

from flask import current_app, g

MIGRATIONS = Path(__file__).parent / "migrations"


def connect():
    db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


def configure(app):
    app.config.setdefault("DATABASE", os.getenv("DATABASE", "cinema.sqlite"))

    @app.teardown_appcontext
    def close_db(error):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with app.app_context():
        db = get_db()
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY)")
            for path in sorted(MIGRATIONS.glob("*.sql")):
                if db.execute("SELECT 1 FROM migrations WHERE name = ?", (path.name,)).fetchone():
                    continue
                statement = ""
                for line in path.read_text(encoding="utf-8").splitlines(True):
                    statement += line
                    if sqlite3.complete_statement(statement):
                        db.execute(statement)
                        statement = ""
                if statement.strip():
                    raise ValueError(f"Незавершённый SQL в {path.name}")
                db.execute("INSERT INTO migrations VALUES (?)", (path.name,))
