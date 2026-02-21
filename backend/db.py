import sqlite3

DB_NAME = "database.db"

def get_db():
    return sqlite3.connect(DB_NAME, check_same_thread=False)
