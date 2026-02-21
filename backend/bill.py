from db import get_db
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
import datetime
import random

# ----------------------------
# TARIFF CONFIGURATION
# ----------------------------
TARIFF = 6.5
FIXED_CHARGE = 120
DAYS = 30

# ----------------------------
# BILL CALCULATION (SYNCED)
# ----------------------------
def calculate_bill():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        COALESCE(SUM(power_used), 0),
        COALESCE(SUM(power_wasted), 0)
    FROM server_load
    """)
    used, wasted = cursor.fetchone()
    conn.close()

    total_power = used + wasted
    wastage_percent = (wasted / total_power * 100) if total_power > 0 else 0

    monthly_units = (total_power / 1000) * DAYS
    energy_charge = monthly_units * TARIFF
    total_bill = energy_charge + FIXED_CHARGE

    potential_saving_units = (wasted * 0.5 / 1000) * DAYS
    potential_saving_amount = potential_saving_units * TARIFF

    if wastage_percent < 10:
        efficiency = "HIGH"
    elif wastage_percent < 25:
        efficiency = "MEDIUM"
    else:
        efficiency = "LOW"

    return {
        "used_power": round(used, 2),
        "wasted_power": round(wasted, 2),
        "wastage_percent": round(wastage_percent, 2),
        "monthly_units": round(monthly_units, 2),
        "energy_charge": round(energy_charge, 2),   # ✅ FIXED
        "fixed_charge": FIXED_CHARGE,
        "total_bill": round(total_bill, 2),
        "efficiency": efficiency,
        "potential_saving_amount": round(potential_saving_amount, 2)
    }

# ----------------------------
# DETAILED PDF BILL
# ----------------------------
def generate_bill_pdf(data):
    file_name = "Smart_Grid_Electricity_Bill.pdf"
    doc = SimpleDocTemplate(file_name, pagesize=A4, margin=30)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Header", fontSize=16, alignment=1))

    content = []

    # Header
    content.append(Paragraph("SMART COMPUTING GRID ELECTRICITY BILL", styles["Header"]))
    content.append(Spacer(1, 10))

    # Consumer details
    consumer_table = Table([
        ["Consumer Name", "Smart Computing Grid"],
        ["Consumer ID", f"SCG-{random.randint(100000,999999)}"],
        ["Billing Date", str(datetime.date.today())],
        ["Billing Period", "Last 30 Days"],
    ], colWidths=[180, 300])

    consumer_table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
    ]))

    content.append(consumer_table)
    content.append(Spacer(1, 12))

    # Energy details
    energy_table = Table([
        ["Useful Power (W)", data["used_power"]],
        ["Wasted Power (W)", data["wasted_power"]],
        ["Wastage (%)", data["wastage_percent"]],
        ["Units Consumed (kWh)", data["monthly_units"]],
    ])

    energy_table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
    ]))

    content.append(Paragraph("<b>Energy Consumption Details</b>", styles["Normal"]))
    content.append(energy_table)
    content.append(Spacer(1, 12))

    # Charges
    charges_table = Table([
        ["Energy Charges (₹)", data["energy_charge"]],
        ["Fixed Charges (₹)", data["fixed_charge"]],
        ["Total Amount Payable (₹)", data["total_bill"]],
    ])

    charges_table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("BACKGROUND", (0,-1), (-1,-1), colors.lightyellow),
    ]))

    content.append(Paragraph("<b>Billing Summary</b>", styles["Normal"]))
    content.append(charges_table)
    content.append(Spacer(1, 12))

    # Efficiency & tips
    content.append(Paragraph("<b>Efficiency & Savings</b>", styles["Normal"]))
    content.append(Paragraph(f"Efficiency Level: {data['efficiency']}", styles["Normal"]))
    content.append(Paragraph(
        f"Estimated Monthly Savings: ₹{data['potential_saving_amount']}",
        styles["Normal"]
    ))

    content.append(Spacer(1, 8))
    content.append(Paragraph("<b>Power Saving Recommendations</b>", styles["Normal"]))

    if data["wastage_percent"] > 25:
        tips = [
            "Redistribute load across servers.",
            "Avoid continuous full-load operation.",
            "Shut down idle servers."
        ]
    elif data["wastage_percent"] > 10:
        tips = [
            "Reduce idle server time.",
            "Monitor peak-load servers."
        ]
    else:
        tips = [
            "System operating efficiently.",
            "Maintain current optimization strategy."
        ]

    for t in tips:
        content.append(Paragraph(f"- {t}", styles["Normal"]))

    content.append(Spacer(1, 10))
    content.append(Paragraph(
        "This is a system-generated bill. No signature required.",
        styles["Italic"]
    ))

    doc.build(content)
    return file_name
