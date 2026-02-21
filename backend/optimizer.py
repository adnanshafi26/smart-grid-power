from db import get_db

MAX_LOAD = 100
POWER_PER_UNIT = 2.5
IDLE_WASTE = 15

def distribute_load(total_load):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM server_load")
    conn.commit()

    servers = [f"Server-{i}" for i in range(1, 7)]
    remaining = total_load

    for server in servers:
        if remaining <= 0:
            load = 0
            status = "IDLE"
            power_used = 0
            power_wasted = IDLE_WASTE

        elif remaining >= MAX_LOAD:
            load = MAX_LOAD
            remaining -= MAX_LOAD
            status = "FULL"
            power_used = load * POWER_PER_UNIT
            power_wasted = power_used * 0.20

        else:
            load = remaining
            remaining = 0
            status = "ACTIVE"
            power_used = load * POWER_PER_UNIT
            power_wasted = power_used * 0.10

        cursor.execute("""
        INSERT INTO server_load
        (server, load, power_used, power_wasted, status)
        VALUES (?, ?, ?, ?, ?)
        """, (server, load, power_used, power_wasted, status))

    conn.commit()
    conn.close()

    return {"message": "Load balanced successfully"}
