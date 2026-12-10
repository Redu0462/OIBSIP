import sqlite3
from datetime import datetime

DB_FILE = "bmi_records.db"


def run(sql, params=(), fetch=False):
    """Open the database, run one SQL command, close it again."""
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.execute(sql, params)
        rows = cursor.fetchall() if fetch else None
        conn.commit()
        return rows
    finally:
        conn.close()


def init_db():
    run(
        """CREATE TABLE IF NOT EXISTS records (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               name TEXT NOT NULL,
               weight_kg REAL NOT NULL,
               height_m REAL NOT NULL,
               bmi REAL NOT NULL,
               category TEXT NOT NULL,
               recorded_at TEXT NOT NULL
           )"""
    )


def add_record(name, weight_kg, height_m, bmi, category):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    run(
        "INSERT INTO records (name, weight_kg, height_m, bmi, category, recorded_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (name, weight_kg, height_m, bmi, category, stamp),
    )


def get_records(name):
    """Return [(recorded_at, bmi, category), ...] oldest first."""
    return run(
        "SELECT recorded_at, bmi, category FROM records WHERE name = ? ORDER BY id",
        (name,),
        fetch=True,
    )


def get_names():
    rows = run("SELECT DISTINCT name FROM records ORDER BY name", fetch=True)
    return [row[0] for row in rows]