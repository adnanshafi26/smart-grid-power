from flask import Flask, jsonify, request, send_file
from threading import Thread
from datetime import datetime
import time
import csv
import os

# PDF imports
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
)
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

app = Flask(__name__)

# -------------------------------------------------
# CONFIGURATION
# -------------------------------------------------
MAX_SERVER_LOAD = 100
POWER_PER_LOAD = 2.0
WASTAGE_PERCENT = 0.15
CSV_FILE = "power_flow_log.csv"
PDF_FILE = "electricity_bill.pdf"
COST_PER_UNIT = 6  # ₹ per kWh

# -------------------------------------------------
# SERVER LIST (6 SERVERS)
# -------------------------------------------------
servers = [
    {"server": "Server-1", "load": 40, "power_used": 80, "power_wasted": 12},
    {"server": "Server-2", "load": 20, "power_used": 40, "power_wasted": 6},
    {"server": "Server-3", "load": 0,  "power_used": 0,  "power_wasted": 0},
    {"server": "Server-4", "load": 0,  "power_used": 0,  "power_wasted": 0},
    {"server": "Server-5", "load": 0,  "power_used": 0,  "power_wasted": 0},
    {"server": "Server-6", "load": 0,  "power_used": 0,  "power_wasted": 0},
]

# -------------------------------------------------
# CSV LOGGER (ACTIVE SERVERS ONLY)
# -------------------------------------------------
def log_to_csv(row):
    file_exists = os.path.exists(CSV_FILE)
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)

# -------------------------------------------------
# LOAD BALANCING LOGIC
# -------------------------------------------------
def balance_load(total_load):
    remaining = total_load

    for server in servers:
        prev_load = server["load"]
        server["load"] = min(remaining, MAX_SERVER_LOAD)
        remaining -= server["load"]

        server["power_used"] = round(server["load"] * POWER_PER_LOAD, 2)

        if server["load"] > 0:
            server["power_wasted"] = round(
                server["power_used"] * WASTAGE_PERCENT, 2
            )

            log_to_csv({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "server": server["server"],
                "load": server["load"],
                "power_used": server["power_used"],
                "power_wasted": server["power_wasted"],
                "flow_change": server["load"] - prev_load
            })
        else:
            server["power_wasted"] = 0.0

# -------------------------------------------------
# AUTO BALANCER (EVERY 1 MINUTE)
# -------------------------------------------------
def auto_balancer():
    while True:
        total_load = sum(s["load"] for s in servers)
        balance_load(total_load)
        time.sleep(60)

Thread(target=auto_balancer, daemon=True).start()

# -------------------------------------------------
# API: SERVERS
# -------------------------------------------------
@app.route("/api/servers")
def get_servers():
    return jsonify(servers)

# -------------------------------------------------
# API: BALANCE
# -------------------------------------------------
@app.route("/api/balance", methods=["POST"])
def api_balance():
    total_load = int(request.json.get("load", 0))
    balance_load(total_load)
    return jsonify({"status": "balanced"})

# -------------------------------------------------
# API: BILL DATA
# -------------------------------------------------
@app.route("/api/bill")
def get_bill():
    used = sum(s["power_used"] for s in servers)
    wasted = sum(s["power_wasted"] for s in servers)
    total_power = used + wasted

    units = (total_power * 24 * 30) / 1000
    total_bill = round(units * COST_PER_UNIT, 2)

    return jsonify({
        "total_bill": total_bill,
        "wastage_percent": round((wasted / total_power) * 100, 2) if total_power else 0,
        "potential_saving_amount": round(total_bill * 0.15, 2)
    })

# -------------------------------------------------
# API: NEAT ELECTRICITY BILL PDF
# -------------------------------------------------
@app.route("/api/bill/pdf")
def generate_bill_pdf():
    doc = SimpleDocTemplate(PDF_FILE, pagesize=A4)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitleStyle",
        parent=styles["Title"],
        alignment=1,
        textColor=colors.darkblue
    )

    elements = []

    # Title
    elements.append(Paragraph("SMART GRID ELECTRICITY BILL", title_style))
    elements.append(Spacer(1, 12))

    # Consumer Details
    consumer_table = Table([
        ["Consumer Type:", "Smart Computing Grid"],
        ["Billing Date:", datetime.now().strftime("%d-%m-%Y")],
        ["Billing Period:", "Monthly"],
        ["Tariff Rate:", f"₹ {COST_PER_UNIT} per kWh"]
    ], colWidths=[200, 300])

    consumer_table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.grey),
        ("BACKGROUND", (0,0), (-1,0), colors.whitesmoke)
    ]))

    elements.append(consumer_table)
    elements.append(Spacer(1, 15))

    # Server-wise Table
    server_data = [["Server", "Load", "Power Used (W)", "Power Wasted (W)"]]
    for s in servers:
        if s["load"] > 0:
            server_data.append([
                s["server"],
                s["load"],
                s["power_used"],
                s["power_wasted"]
            ])

    server_table = Table(server_data, colWidths=[120, 80, 150, 150])
    server_table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("ALIGN", (1,1), (-1,-1), "CENTER")
    ]))

    elements.append(Paragraph("Server-wise Power Consumption", styles["Heading2"]))
    elements.append(server_table)
    elements.append(Spacer(1, 15))

    # Calculation
    total_power = sum(s["power_used"] + s["power_wasted"] for s in servers)
    units = (total_power * 24 * 30) / 1000
    amount = round(units * COST_PER_UNIT, 2)

    summary_table = Table([
        ["Total Units Consumed (kWh)", f"{units:.2f}"],
        ["Energy Charges (₹)", f"{amount}"],
        ["Total Amount Payable (₹)", f"{amount}"]
    ], colWidths=[300, 200])

    summary_table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.whitesmoke),
        ("BACKGROUND", (0,2), (-1,2), colors.lightyellow)
    ]))

    elements.append(Paragraph("Billing Summary", styles["Heading2"]))
    elements.append(summary_table)

    doc.build(elements)
    return send_file(PDF_FILE, as_attachment=True)

# -------------------------------------------------
# API: CSV LOG
# -------------------------------------------------
@app.route("/api/logs")
def download_logs():
    return send_file(CSV_FILE, as_attachment=True)

# -------------------------------------------------
# RUN APP
# -------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
