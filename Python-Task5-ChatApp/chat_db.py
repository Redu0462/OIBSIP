import hashlib
import hmac
import os
import sqlite3
from datetime import datetime

DB_FILE = "chat.db"
ITERATIONS = 200_000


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
    run("""CREATE TABLE IF NOT EXISTS users (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               username TEXT UNIQUE NOT NULL COLLATE NOCASE,
               salt BLOB NOT NULL,
               password_hash BLOB NOT NULL)""")
    run("CREATE TABLE IF NOT EXISTS rooms (name TEXT PRIMARY KEY COLLATE NOCASE)")
    run("""CREATE TABLE IF NOT EXISTS messages (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               room TEXT NOT NULL,
               username TEXT NOT NULL,
               text TEXT NOT NULL,
               sent_at TEXT NOT NULL)""")
    run("INSERT OR IGNORE INTO rooms (name) VALUES ('general')")


# ---------- users ----------

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def register_user(username, password):
    """Return (True, "") on success, or (False, reason)."""
    username = username.strip()
    if not 3 <= len(username) <= 20:
        return False, "Username must be 3-20 characters."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    salt = os.urandom(16)
    try:
        run("INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?)",
            (username, salt, hash_password(password, salt)))
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    return True, ""


def verify_user(username, password):
    """Return True if the username exists and the password matches."""
    rows = run("SELECT salt, password_hash FROM users WHERE username = ?",
               (username.strip(),), fetch=True)
    if not rows:
        return False
    salt, stored_hash = rows[0]
    return hmac.compare_digest(stored_hash, hash_password(password, salt))


# ---------- rooms ----------

def create_room(name):
    """Return (True, clean_name) or (False, reason)."""
    name = name.strip()
    if not 1 <= len(name) <= 20:
        return False, "Room name must be 1-20 characters."
    run("INSERT OR IGNORE INTO rooms (name) VALUES (?)", (name,))
    return True, name


def get_rooms():
    return [row[0] for row in run("SELECT name FROM rooms ORDER BY name", fetch=True)]


# ---------- messages ----------

def save_message(room, username, text):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    run("INSERT INTO messages (room, username, text, sent_at) VALUES (?, ?, ?, ?)",
        (room, username, text, stamp))


def get_history(room, limit=50):
    """Return the last `limit` messages as [(username, text, sent_at), ...], oldest first."""
    rows = run("SELECT username, text, sent_at FROM messages WHERE room = ? "
               "ORDER BY id DESC LIMIT ?", (room, limit), fetch=True)
    return list(reversed(rows))


def canonical_username(username):
    """Return the username exactly as stored (fixes capital letters)."""
    rows = run("SELECT username FROM users WHERE username = ?",
               (username.strip(),), fetch=True)
    return rows[0][0] if rows else username.strip()