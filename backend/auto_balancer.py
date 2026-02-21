import time
import csv
from datetime import datetime
from threading import Thread
from app import servers  # same servers list used by API

CSV_FILE = "power_flow_log.csv"

def log_to_csv(data):
    file_exists = False
    try:
        with open(CSV_FILE, "r"):
            file_exists = True
    except:
        pass

    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)

def auto_balance_loop():
    while True:
        total_load = sum(s["load"] for s in servers)

        remaining = total_load
        for server in servers:
            prev_load = server["load"]
            server["load"] = min(remaining, 100)
            remaining -= server["load"]

            server["power_used"] = server["load"] * 2
            server["power_wasted"] = max(0, (100 - server["load"]) * 0.5)

            # 🔁 Log power movement
            log_to_csv({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "server": server["server"],
                "load": server["load"],
                "power_used": server["power_used"],
                "power_wasted": server["power_wasted"],
                "flow_change": server["load"] - prev_load
            })

        time.sleep(60)  # ⏱ every minute
