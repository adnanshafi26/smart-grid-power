import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ----------------------------
# SERVER LOAD TABLE
# ----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS server_load (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    server TEXT,
    load REAL,
    power_used REAL,
    power_wasted REAL,
    status TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# ----------------------------
# USERS TABLE (FOR LOGIN)
# ----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    purpose TEXT NOT NULL,
    institution_id TEXT NOT NULL
)
""")

conn.commit()
conn.close()

print("✅ Database and tables created successfully")
print("📍 DB Path:", DB_PATH)
