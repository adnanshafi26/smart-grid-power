import streamlit as st
import requests
import pandas as pd
import altair as alt
from datetime import datetime, timedelta

# -------------------------------------------------
# AUTH CHECK
# -------------------------------------------------
if "logged_in" not in st.session_state:
    st.switch_page("login.py")

st.set_page_config(layout="wide")
st.title("⚡ Smart Computing Grid Dashboard")

# -------------------------------------------------
# SESSION STATE INIT
# -------------------------------------------------
if "optimization_history" not in st.session_state:
    st.session_state.optimization_history = []

if "load_history" not in st.session_state:
    st.session_state.load_history = []

if "server_history" not in st.session_state:
    st.session_state.server_history = []

# -------------------------------------------------
# BACKEND API
# -------------------------------------------------
SERVERS_URL = "http://127.0.0.1:5000/api/servers"
BALANCE_URL = "http://127.0.0.1:5000/api/balance"
BILL_URL = "http://127.0.0.1:5000/api/bill"

servers_resp = requests.get(SERVERS_URL)
bill_resp = requests.get(BILL_URL)

if servers_resp.status_code != 200:
    st.error("Backend not running")
    st.stop()

df = pd.DataFrame(servers_resp.json())
bill = bill_resp.json()

if df.empty:
    st.warning("No server data available")
    st.stop()

# -------------------------------------------------
# SAVE FULL SERVER SNAPSHOT
# -------------------------------------------------
def save_server_snapshot():
    snap = df.copy()
    snap["timestamp"] = datetime.now()
    st.session_state.server_history.append(snap)

# -------------------------------------------------
# 1️⃣ SYSTEM OVERVIEW
# -------------------------------------------------
st.subheader("📊 System Overview")

total_load = int(df["load"].sum())
total_power_used = df["power_used"].sum()
total_power_wasted = df["power_wasted"].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("🔌 Total Load", total_load)
c2.metric("⚡ Power Used", f"{total_power_used:.1f} W")
c3.metric("♻ Power Wasted", f"{total_power_wasted:.1f} W")
c4.metric("💰 Bill", f"₹ {bill['total_bill']}")

st.divider()

# -------------------------------------------------
# 2️⃣ LOAD OPTIMIZATION
# -------------------------------------------------
st.subheader("⚙ Load Optimization")

mode = st.radio("Optimization Mode", ["Manual", "Auto"], horizontal=True)

if mode == "Manual":
    new_load = st.slider("Set Total Load (0–1000)", 0, 1000, total_load)

    if st.button("Apply Manual Optimization"):
        save_server_snapshot()
        st.session_state.load_history.append(df[["server", "load"]].copy())
        requests.post(BALANCE_URL, json={"load": new_load})
        st.session_state.optimization_history.append({
            "time": datetime.now(),
            "mode": "Manual",
            "load": new_load
        })
        st.success("Manual optimization applied")
        st.rerun()

else:
    if st.button("Run Auto Optimization"):
        save_server_snapshot()
        st.session_state.load_history.append(df[["server", "load"]].copy())
        requests.post(BALANCE_URL, json={"load": total_load})
        st.session_state.optimization_history.append({
            "time": datetime.now(),
            "mode": "Auto",
            "load": total_load
        })
        st.success("Auto optimization completed")
        st.rerun()

st.divider()

# -------------------------------------------------
# 3️⃣ SERVER STATUS
# -------------------------------------------------
st.subheader("🖥 Server Status")

df["status"] = df["load"].apply(
    lambda x: "High" if x >= 80 else "Medium" if x >= 40 else "Low"
)

st.dataframe(
    df[["server", "load", "power_used", "power_wasted", "status"]],
    use_container_width=True
)

st.divider()

# -------------------------------------------------
# 🌡 TEMPERATURE
# -------------------------------------------------
st.subheader("🌡 Server Temperature")

df["temperature"] = 25 + (df["load"] * 0.5)
df["temp_status"] = df["temperature"].apply(
    lambda t: "Overheated" if t >= 70 else "Warm" if t >= 50 else "Normal"
)

st.dataframe(
    df[["server", "temperature", "temp_status"]],
    use_container_width=True
)

st.divider()

# -------------------------------------------------
# 📈 LOAD ANALYSIS (DYNAMIC – LOAD BALANCING)
# -------------------------------------------------
st.subheader("📈 Load Analysis (Dynamic – Load Balancing)")

frames = []

if st.session_state.load_history:
    prev_df = st.session_state.load_history[-1]

    for i in range(10):
        step = prev_df.copy()
        progress = i / 9  # 0 → 1 (reduction progress)

        # 🔥 LOAD BALANCING (ONLY DECREASE)
        step["load"] = prev_df["load"] - (
            progress * (prev_df["load"] - df["load"])
        )

        step["status"] = step["load"].apply(
            lambda x: "High" if x >= 80 else "Medium" if x >= 40 else "Low"
        )

        step["frame"] = i
        frames.append(step)

    anim_df = pd.concat(frames)

else:
    for i in range(10):
        step = df[["server", "load", "status"]].copy()
        step["frame"] = i
        frames.append(step)

    anim_df = pd.concat(frames)

frame_selector = alt.selection_point(
    fields=["frame"],
    bind=alt.binding_range(min=0, max=9, step=1),
    value=[{"frame": 0}]
)

animated_chart = alt.Chart(anim_df).mark_bar().encode(
    x=alt.X("server:N", title="Server"),
    y=alt.Y("load:Q", title="Load"),
    color=alt.Color(
        "status:N",
        scale=alt.Scale(
            domain=["Low", "Medium", "High"],
            range=["skyblue", "orange", "red"]
        ),
        legend=alt.Legend(title="Load Status")
    ),
    tooltip=["server", "load", "status"]
).add_params(
    frame_selector
).transform_filter(
    frame_selector
).properties(height=300)

st.altair_chart(animated_chart, use_container_width=True)

st.caption(
    "🔽 Slider shows progressive load reduction and balancing "
    "(0 = before optimization, 9 = fully balanced)"
)

st.divider()

# -------------------------------------------------
# ⚡ POWER ANALYSIS
# -------------------------------------------------
st.subheader("⚡ Power Consumption")

power_df = df.melt(
    id_vars=["server"],
    value_vars=["power_used", "power_wasted"],
    var_name="Type",
    value_name="Power"
)

power_chart = alt.Chart(power_df).mark_bar().encode(
    x="server:N",
    y="Power:Q",
    color="Type:N",
    tooltip=["server", "Type", "Power"]
).properties(height=300)

st.altair_chart(power_chart, use_container_width=True)

st.divider()

# -------------------------------------------------
# 🕒 OPTIMIZATION HISTORY
# -------------------------------------------------
st.subheader("🕒 Optimization History")

if st.session_state.optimization_history:
    hist_df = pd.DataFrame(st.session_state.optimization_history)
    hist_df["time"] = hist_df["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    st.dataframe(hist_df, use_container_width=True)
else:
    st.info("No optimization history available")

st.divider()

# -------------------------------------------------
# 📆 POWER TREND
# -------------------------------------------------
st.subheader("📆 Power Usage Trend")

trend = []
today = datetime.now()

for i in range(30):
    trend.append({
        "date": today - timedelta(days=i),
        "power_used": total_power_used * (0.8 + (i % 5) / 10)
    })

trend_df = pd.DataFrame(trend)

trend_chart = alt.Chart(trend_df).mark_line(point=True).encode(
    x="date:T",
    y="power_used:Q"
).properties(height=300)

st.altair_chart(trend_chart, use_container_width=True)

st.divider()

# -------------------------------------------------
# 🌍 GREEN COMPUTING
# -------------------------------------------------
st.subheader("🌍 Green Computing")

monthly_kwh = (total_power_used * 24 * 30) / 1000
co2 = monthly_kwh * 0.82
trees_saved = co2 / 21

g1, g2, g3 = st.columns(3)
g1.metric("Monthly Energy", f"{monthly_kwh:.2f} kWh")
g2.metric("CO₂ Emission", f"{co2:.2f} kg")
g3.metric("🌳 Trees Saved", f"{trees_saved:.1f}")

st.divider()

# -------------------------------------------------
# ⬇ EXPORT FULL SERVER HISTORY
# -------------------------------------------------
st.subheader("⬇ Export Server Data (Full History)")

if st.session_state.server_history:
    full_history_df = pd.concat(
        st.session_state.server_history,
        ignore_index=True
    )

    st.download_button(
        "Download Full Server History CSV",
        full_history_df.to_csv(index=False).encode("utf-8"),
        "smart_grid_full_server_history.csv",
        "text/csv"
    )
else:
    st.warning("No historical server data available yet")

st.divider()

# -------------------------------------------------
# 💰 BILL SUMMARY
# -------------------------------------------------
st.subheader("💰 Electricity Bill Summary")

b1, b2, b3 = st.columns(3)
b1.metric("Total Bill", bill["total_bill"])
b2.metric("Wastage %", bill["wastage_percent"])
b3.metric("Potential Savings", bill["potential_saving_amount"])

if st.button("📄 Download Bill PDF"):
    st.markdown("[Download PDF](http://127.0.0.1:5000/api/bill/pdf)")
