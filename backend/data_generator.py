import random
import time
from datetime import datetime
from db import get_db

conn = get_db()
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS server_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    server TEXT,
    cpu REAL,
    gpu REAL,
    ram REAL,
    temp REAL,
    power REAL,
    waste REAL,
    status TEXT,
    timestamp TEXT
)
""")
conn.commit()

servers = [f"Server-{i}" for i in range(1, 7)]

def generate_data():
    for s in servers:
        cpu = random.uniform(10, 95)
        gpu = random.uniform(5, 90)
        ram = random.uniform(20, 95)
        temp = random.uniform(30, 85)

        power = cpu*0.7 + gpu*0.5 + ram*0.3 + temp*0.2
        waste = max(0, power - 120)

        status = "NORMAL"
        if cpu > 80 or temp > 75:
            status = "OVERLOADED"

        cursor.execute("""
        INSERT INTO server_data
        (server, cpu, gpu, ram, temp, power, waste, status, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (s, cpu, gpu, ram, temp, power, waste, status, datetime.now()))

    conn.commit()

while True:
    generate_data()
    time.sleep(5)
