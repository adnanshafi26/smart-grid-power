import streamlit as st
import sqlite3
import os

# -----------------------------
# ABSOLUTE DB PATH (FINAL FIX)
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "backend", "database.db"))

def get_db():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

st.set_page_config(page_title="Login", layout="centered")
st.title("🔐 Smart Grid Access Login")

menu = st.radio("Select Option", ["Login", "Sign Up"])

# -----------------------------
# SIGN UP
# -----------------------------
if menu == "Sign Up":
    st.subheader("📝 Register")

    name = st.text_input("Name")
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    purpose = st.selectbox(
        "Purpose of Usage",
        ["Company", "Mall", "School", "Hospital", "University", "Data Center"]
    )

    institution_id = st.text_input("Institution / Mall / Company ID")

    if st.button("Create Account"):
        if not all([name, email, password, institution_id]):
            st.error("All fields are required")
        else:
            conn = get_db()
            cursor = conn.cursor()
            try:
                cursor.execute("""
                INSERT INTO users (name, email, password, purpose, institution_id)
                VALUES (?, ?, ?, ?, ?)
                """, (name, email, password, purpose, institution_id))
                conn.commit()
                st.success("Account created successfully. Please login.")
            except Exception as e:
                st.error("Error creating account")
                st.write(e)
            finally:
                conn.close()

# -----------------------------
# LOGIN
# -----------------------------
if menu == "Login":
    st.subheader("🔑 Login")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT name, purpose FROM users
        WHERE email=? AND password=?
        """, (email, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            st.session_state["logged_in"] = True
            st.session_state["user_name"] = user[0]
            st.session_state["purpose"] = user[1]
            st.success("Login successful")
            st.switch_page("pages/dashboard.py")

        else:
            st.error("Invalid email or password")
