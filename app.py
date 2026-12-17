import io
import pandas as pd
import streamlit as st

from database import (
    create_tables, seed_states, get_states, get_lgas, get_wards,
    get_polling_units, get_elections, get_stats, execute, rows,
    import_admin_csv
)

st.set_page_config(page_title="NEIMS 2027", page_icon="🗳️", layout="wide")
create_tables()
seed_states()

st.title("🗳️ NEIMS 2027")
st.subheader("National Election Information Management System")
st.caption("Nigeria-wide election monitoring, data management and AI-assisted analysis")
st.warning(
    "Prototype notice: this app does not currently connect to INEC or receive live official results. "
    "Only import data from authorised, documented sources. Observer submissions and analytical flags "
    "are not official results or proof of misconduct."
)

MENU = st.sidebar.radio("Navigation", [
    "National Overview", "Administrative Data", "Elections",
    "Election Results", "Polling Unit Tracker", "AI Anomaly Review",
    "Observer Submissions", "Reports"
])

def state_options():
    return get_states()

if MENU == "National Overview":
    st.header("National Overview")
    stats = get_stats()
    cols = st.columns(4)
    cols[0].metric("States + FCT", stats["states"])
    cols[1].metric("LGAs loaded", stats["lgas"])
    cols[2].metric("Wards loaded", stats["wards"])
    cols[3].metric("Polling units loaded", stats["polling_units"])
    cols = st.columns(3)
    cols[0].metric("Result records", stats["results"])
    cols[1].metric("Verified result records", stats["verified"])
    cols[2].metric("Observer submissions", stats["observers"])
    st.info("The 37 state/FCT names are seeded. LGA, ward and polling-unit counts remain zero until verified administrative data is imported.")
    with st.expander("View registered states and FCT"):
        st.dataframe(pd.DataFrame(state_options()), use_container_width=True)

elif MENU == "Administrative Data":
    st.header("Administrative Data")
    st.write("Load verified administrative records in order: LGAs, then wards, then polling units.")
    st.warning("Use an official or otherwise authorised source. Do not invent missing administrative records.")
    level = st.selectbox("Data level to import", ["LGA", "Ward", "Polling unit"])
    templates = {
        "LGA": "state_name,lga_name\nEnugu,Aninri\n",
        "Ward": "state_name,lga_name,ward_name\nEnugu,Aninri,Example Ward Name\n",
        "Polling unit": "state_name,lga_name,ward_name,polling_unit_code,polling_unit_name\nEnugu,Aninri,Example Ward Name,PU001,Example Polling Unit\n"
    }
    st.code(templates[level], language="csv")
    uploaded = st.file_uploader("Upload CSV", type=["csv"])
    if uploaded and st.button("Import administrative data"):
        try:
            count = import_admin_csv(uploaded, level)
            st.success(f"Processed {count} rows. Duplicate records were skipped.")
        except Exception as e:
            st.error(str(e))
    st.caption("CSV headers must match the template exactly. Import LGAs before wards, and wards before polling units.")

elif MENU == "Elections":
    st.header("Election Setup")
    with st.form("election_form"):
        name = st.text_input("Election name", placeholder="e.g. 2027 Presidential Election")
        date = st.date_input("Election date")
        etype = st.selectbox("Election type", ["Presidential", "Governorship", "National Assembly", "State Assembly", "Local Government", "Other"])
        submitted = st.form_submit_button("Create election")
    if submitted:
        if not name.strip():
            st.error("Enter an election name.")
        else:
            execute("INSERT INTO elections(election_name,election_date,election_type) VALUES(?,?,?)",
                    (name.strip(), str(date), etype))
            st.success("Election created.")
    elections = get_elections()
    if elections:
        st.dataframe(pd.DataFrame(elections), use_container_width=True)

elif MENU == "Election Results":
    st.header("Election Results")
    elections = get_elections()
    units = get_polling_units()
    if not elections:
        st.info("Create an election first.")
    elif not units:
        st.info("Import polling-unit administrative data before recording results.")
    else:
        election_map = {f'{e["election_name"]} (ID {e["id"]})': e["id"] for e in elections}
        unit_map = {f'{u["state_name"]} / {u["lga_name"]} / {u["ward_name"]} / {u["polling_unit_code"]}': u["id"] for u in units}
        with st.form("result_form"):
            election_label = st.selectbox("Election", list(election_map))
            unit_label = st.selectbox("Polling unit", list(unit_map))
            party = st.text_input("Party name or abbreviation")
            votes = st.number_input("Votes", min_value=0, step=1)
            accredited = st.number_input("Accredited voters (optional; enter 0 if unknown)", min_value=0, step=1)
            registered = st.number_input("Registered voters (optional; enter 0 if unknown)", min_value=0, step=1)
            source = st.selectbox("Source type", ["Authorised official source", "Observer submission", "Other documented source"])
            reference = st.text_input("Source reference / URL / document ID")
            save = st.form_submit_button("Save result as Pending")
        if save:
            if not party.strip():
                st.error("Enter a party name.")
            else:
                execute("""INSERT INTO election_results
                    (election_id,polling_unit_id,party,votes,accredited_voters,registered_voters,source,source_reference)
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (election_map[election_label], unit_map[unit_label], party.strip(), int(votes),
                     int(accredited) or None, int(registered) or None, source, reference.strip() or None))
                st.success("Result saved with Pending verification status.")
    result_rows = rows("""SELECT er.id,e.election_name,s.state_name,l.lga_name,w.ward_name,
        pu.polling_unit_code,er.party,er.votes,er.source,er.verification_status,er.received_at
        FROM election_results er JOIN elections e ON e.id=er.election_id
        JOIN polling_units pu ON pu.id=er.polling_unit_id JOIN wards w ON w.id=pu.ward_id
        JOIN local_governments l ON l.id=w.lga_id JOIN states s ON s.id=l.state_id
        ORDER BY er.id DESC""")
    if result_rows:
        st.dataframe(pd.DataFrame(result_rows), use_container_width=True)
        pending = [r for r in result_rows if r["verification_status"] == "Pending"]
        if pending:
            selected = st.selectbox("Select pending result ID to verify", [r["id"] for r in pending])
            if st.button("Mark selected result as Verified"):
                execute("UPDATE election_results SET verification_status='Verified' WHERE id=?", (selected,))
                st.success("Verification status updated. Ensure the source has been checked before verifying.")

elif MENU == "Polling Unit Tracker":

    st.header("Polling Unit Tracker")

    states = get_states()

    state = st.selectbox(
        "State / FCT",
        [s["state_name"] for s in states],
        key="tracker_state"
    )

    state_row = next(
        s for s in states
        if s["state_name"] == state
    )

    lgas = get_lgas(state_row["id"])

    if lgas:
        lga = st.selectbox(
            "LGA",
            lgas,
            format_func=lambda x: x["lga_name"]
        )

        wards = get_wards(lga["id"])

        if wards:
            ward = st.selectbox(
                "Ward",
                wards,
                format_func=lambda x: x["ward_name"]
            )

            pu = get_polling_units(ward["id"])

            st.metric("Polling Units in Selected Ward", len(pu))

            if pu:
                st.dataframe(pu, use_container_width=True)

        else:
            st.info("No wards imported for this LGA yet.")

    else:
        st.info("No LGA records imported for this state yet.")

elif MENU == "AI Anomaly Review":
    st.header("AI-assisted Anomaly Review")
    st.warning("This first version uses transparent validation rules, not a trained AI model. A flag is a prompt for human review, not a finding of fraud.")
    candidates = rows("""SELECT er.id,er.election_id,er.polling_unit_id,er.party,er.votes,
        er.accredited_voters,er.registered_voters,er.verification_status,
        pu.polling_unit_code,w.ward_name,l.lga_name,s.state_name,e.election_name
        FROM election_results er JOIN polling_units pu ON pu.id=er.polling_unit_id
        JOIN wards w ON w.id=pu.ward_id JOIN local_governments l ON l.id=w.lga_id
        JOIN states s ON s.id=l.state_id JOIN elections e ON e.id=er.election_id""")
    flags = []
    # Evaluate aggregate votes per polling unit, not individual party lines.
    grouped = {}
    for r in candidates:
        key = (r["election_id"], r["polling_unit_id"])
        grouped.setdefault(key, []).append(r)
    for (eid, puid), group in grouped.items():
        total_votes = sum(r["votes"] for r in group)
        first = group[0]
        if first["accredited_voters"] is not None and total_votes > first["accredited_voters"]:
            flags.append((eid, puid, "Votes exceed accredited voters",
                          f"Party vote total ({total_votes}) exceeds accredited voters ({first['accredited_voters']}). Check source and data entry."))
        if first["registered_voters"] is not None and total_votes > first["registered_voters"]:
            flags.append((eid, puid, "Votes exceed registered voters",
                          f"Party vote total ({total_votes}) exceeds registered voters ({first['registered_voters']}). Check source and data entry."))
    if st.button("Run validation checks"):
        for eid, puid, kind, detail in flags:
            execute("""INSERT INTO anomaly_flags(election_id,polling_unit_id,flag_type,details)
                VALUES(?,?,?,?)""", (eid, puid, kind, detail))
        st.success(f"Validation complete. {len(flags)} potential issue(s) flagged.")
    saved_flags = rows("""SELECT af.id,e.election_name,s.state_name,l.lga_name,pu.polling_unit_code,
        af.flag_type,af.details,af.status,af.created_at
        FROM anomaly_flags af JOIN elections e ON e.id=af.election_id
        JOIN polling_units pu ON pu.id=af.polling_unit_id JOIN wards w ON w.id=pu.ward_id
        JOIN local_governments l ON l.id=w.lga_id JOIN states s ON s.id=l.state_id
        ORDER BY af.id DESC""")
    if saved_flags:
        st.dataframe(pd.DataFrame(saved_flags), use_container_width=True)
    else:
        st.info("No saved flags. Add results and run validation checks.")

elif MENU == "Observer Submissions":
    st.header("Observer Submissions")
    units = get_polling_units()
    unit_map = {"Not specified": None}
    unit_map.update({f'{u["state_name"]} / {u["lga_name"]} / {u["ward_name"]} / {u["polling_unit_code"]}': u["id"] for u in units})
    with st.form("observer_form"):
        observer = st.text_input("Observer name")
        contact = st.text_input("Contact (optional)")
        unit_label = st.selectbox("Polling unit (optional)", list(unit_map))
        report_type = st.selectbox("Report type", ["Opening", "Accreditation", "Voting", "Counting", "Result-sheet issue", "Security", "Accessibility", "Other"])
        description = st.text_area("Report details")
        reference = st.text_input("Evidence reference (optional; do not upload sensitive personal data)")
        submit = st.form_submit_button("Submit observer report")
    if submit:
        if not observer.strip() or not description.strip():
            st.error("Observer name and report details are required.")
        else:
            execute("""INSERT INTO observer_submissions
                (observer_name,observer_contact,polling_unit_id,report_type,description,source_reference)
                VALUES(?,?,?,?,?,?)""",
                (observer.strip(), contact.strip() or None, unit_map[unit_label], report_type,
                 description.strip(), reference.strip() or None))
            st.success("Observer report received and marked Pending.")
    submissions = rows("SELECT id,observer_name,report_type,description,status,submitted_at FROM observer_submissions ORDER BY id DESC")
    if submissions:
        st.dataframe(pd.DataFrame(submissions), use_container_width=True)

elif MENU == "Reports":
    st.header("Reports")
    stats = get_stats()
    st.subheader("System coverage")
    st.dataframe(pd.DataFrame([{"Metric": k.replace("_", " ").title(), "Count": v} for k, v in stats.items()]), use_container_width=True)
    result_rows = rows("""SELECT e.election_name,s.state_name,l.lga_name,w.ward_name,
        pu.polling_unit_code,er.party,er.votes,er.source,er.verification_status,er.received_at
        FROM election_results er JOIN elections e ON e.id=er.election_id
        JOIN polling_units pu ON pu.id=er.polling_unit_id JOIN wards w ON w.id=pu.ward_id
        JOIN local_governments l ON l.id=w.lga_id JOIN states s ON s.id=l.state_id
        ORDER BY e.election_name,s.state_name,l.lga_name""")
    if result_rows:
        csv_data = pd.DataFrame(result_rows).to_csv(index=False).encode("utf-8")
        st.download_button("Download results CSV", csv_data, "neims_results.csv", "text/csv")
    else:
        st.info("No result records available to export yet.")
