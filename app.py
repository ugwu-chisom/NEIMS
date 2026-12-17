
import streamlit as st
from database2 import (
    connect_db,
    create_tables,
    seed_states,
    get_states
)

# ============================================================
# 1. DATABASE INITIALIZATION
# ============================================================

create_tables()
seed_states()


# ============================================================
# 2. DATABASE STATISTICS
# ============================================================

def get_database_stats():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM states")
    states = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM local_governments")
    lgas = cursor.fetchone()[0]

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

    return states, lgas, polling_units, results, verified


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

st.subheader(
    "National Election Information Management System"
)

st.write(
    "Nationwide Election Monitoring, Data Collection and AI Analysis."
)

st.divider()


# ============================================================
# 5. SIDEBAR NAVIGATION
# ============================================================

st.sidebar.title("NEIMS Navigation")

MENU = st.sidebar.radio(
    "Select a section:",
    [
        "National Overview",
        "Live Election Results",
        "State Analysis",
        "Polling Unit Tracker",
        "Polling Unit Management",
        "AI Anomaly Detection",
        "Observer Submission",
        "Reports"
    ]
)


# ============================================================
# 6. NATIONAL OVERVIEW
# ============================================================

if MENU == "National Overview":

    st.header("National Election Overview")

    states, lgas, polling_units, results, verified = (
        get_database_stats()
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("States + FCT", states)
    col2.metric("LGAs Registered", lgas)
    col3.metric("Polling Units", polling_units)
    col4.metric("Results Received", results)
    col5.metric("Verified Results", verified)

    st.success("National database connected successfully!")

    st.subheader("National Coverage")

    state_list = get_states()

    st.write(f"Registered states and FCT: {len(state_list)}")

    with st.expander("View registered states and FCT"):
        for state in state_list:
            st.write(f"• {state}")

    st.subheader("System Status")

    st.write("Data Collection: Not connected")
    st.write("Database: Connected")
    st.write("AI Model: Not trained")
    st.write("Live Monitoring: Not activated")


# ============================================================
# 7. LIVE ELECTION RESULTS
# ============================================================

elif MENU == "Live Election Results":

    st.header("Live Election Results")

    st.info(
        "This module will display election results "
        "received from authorised sources."
    )


# ============================================================
# 8. STATE ANALYSIS
# ============================================================

elif MENU == "State Analysis":

    st.header("National State Analysis")

    states = get_states()

    selected_state = st.selectbox(
        "Select a state or FCT",
        states
    )

    st.subheader(f"{selected_state} Analysis")

    st.info(
        "State-level election analysis will be developed here."
    )


# ============================================================
# 9. POLLING UNIT TRACKER
# ============================================================

elif MENU == "Polling Unit Tracker":

    st.header("National Polling Unit Tracker")

    st.info(
        "This module will monitor polling unit submissions "
        "across Nigeria."
    )


# ============================================================
# 10. POLLING UNIT MANAGEMENT
# ============================================================

elif MENU == "Polling Unit Management":

    st.header("National Polling Unit Management")

    st.info(
        "This module will manage polling units across "
        "all states and the FCT."
    )


# ============================================================
# 11. AI ANOMALY DETECTION
# ============================================================

elif MENU == "AI Anomaly Detection":

    st.header("AI-Powered Anomaly Detection")

    st.info(
        "This module will flag unusual election data "
        "for further investigation."
    )


# ============================================================
# 12. OBSERVER SUBMISSION
# ============================================================

elif MENU == "Observer Submission":

    st.header("Election Observer Submission")

    st.info(
        "This module will receive and manage observer reports."
    )


# ============================================================
# 13. REPORTS
# ============================================================

elif MENU == "Reports":

    st.header("National Election Reports")

    st.info(
        "This module will generate national and state-level reports."
    )


# ============================================================
# 14. FOOTER
# ============================================================

st.divider()

st.caption(
    "NEIMS 2027 | National Election Information Management System"
)
