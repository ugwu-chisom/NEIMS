
import streamlit as st
from database import connect_db, create_tables

# ============================================================
# 1. DATABASE INITIALIZATION
# ============================================================

create_tables()


# ============================================================
# 2. DATABASE STATISTICS FUNCTION
# ============================================================

def get_database_stats():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM polling_units")
    polling_units = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM election_results")
    results = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM election_results
        WHERE verification_status = 'Verified'
    """)
    verified = cursor.fetchone()[0]

    conn.close()

    return polling_units, results, verified


# ============================================================
# 3. APPLICATION CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="NEIMS 2027",
    page_icon="🗳️",
    layout="wide"
)


# ============================================================
# 4. APPLICATION HEADER
# ============================================================

st.title("🗳️ NEIMS 2027")
st.subheader("National Election Information Management System")

st.write("Enugu State Election Monitoring and AI Analysis.")

st.divider()


# ============================================================
# 5. SIDEBAR NAVIGATION
# ============================================================

st.sidebar.title("NEIMS Navigation")

MENU = st.sidebar.radio(
    "Select a section:",
    [
        "Overview",
        "Live Election Results",
        "State Analysis",
        "Polling Unit Tracker",
        "AI Anomaly Detection",
        "Observer Submission",
        "Reports"
    ]
)


# ============================================================
# 6. DASHBOARD SECTIONS
# ============================================================

if MENU == "Overview":

    st.header("Election Overview")

    # Retrieve database statistics
    polling_units, results, verified = get_database_stats()

    # Display dashboard metrics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("State Coverage", "Enugu")
    col2.metric("Polling Units", polling_units)
    col3.metric("Results Received", results)
    col4.metric("Verified Results", verified)

    st.success("NEIMS database connected successfully!")

    st.subheader("System Status")

    st.write("Data Collection: Not connected")
    st.write("Database: Connected")
    st.write("AI Model: Not trained")
    st.write("Live Monitoring: Not Activated")


elif MENU == "Live Election Results":

    st.header("Live Election Results")

    st.info(
        "This module will display incoming election results."
    )


elif MENU == "State Analysis":

    st.header("Enugu State Analysis")

    st.info(
        "This module will provide analysis of election data for Enugu State."
    )


elif MENU == "Polling Unit Tracker":

    st.header("Polling Unit Tracker")

    st.info(
        "This module will track polling unit submissions."
    )


elif MENU == "AI Anomaly Detection":

    st.header("AI Anomaly Detection")

    st.info(
        "This module will detect anomalies in election data using AI."
    )


elif MENU == "Observer Submission":

    st.header("Observer Submission")

    st.info(
        "This module will manage observers' reports."
    )


elif MENU == "Reports":

    st.header("Election Reports")

    st.info(
        "This module will generate downloadable reports."
    )


# ============================================================
# 7. FOOTER
# ============================================================

st.divider()

st.caption(
    "NEIMS 2027 | Developed by UGWU CHISOM | All Rights Reserved."
)
