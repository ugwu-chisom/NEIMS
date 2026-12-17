import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("NEIMS_DB_PATH", "neims_2027.db")

NIGERIAN_STATES = [
    "Abia", "Adamawa", "Akwa Ibom", "Anambra", "Bauchi", "Bayelsa",
    "Benue", "Borno", "Cross River", "Delta", "Ebonyi", "Edo",
    "Ekiti", "Enugu", "Gombe", "Imo", "Jigawa", "Kaduna", "Kano",
    "Katsina", "Kebbi", "Kogi", "Kwara", "Lagos", "Nasarawa",
    "Niger", "Ogun", "Ondo", "Osun", "Oyo", "Plateau", "Rivers",
    "Sokoto", "Taraba", "Yobe", "Zamfara",
    "Federal Capital Territory"
]

@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def create_tables():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS states (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            state_name TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS local_governments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lga_name TEXT NOT NULL,
            state_id INTEGER NOT NULL,
            UNIQUE(lga_name, state_id),
            FOREIGN KEY(state_id) REFERENCES states(id)
        );
        CREATE TABLE IF NOT EXISTS wards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ward_name TEXT NOT NULL,
            lga_id INTEGER NOT NULL,
            UNIQUE(ward_name, lga_id),
            FOREIGN KEY(lga_id) REFERENCES local_governments(id)
        );
        CREATE TABLE IF NOT EXISTS polling_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            polling_unit_code TEXT NOT NULL UNIQUE,
            polling_unit_name TEXT,
            ward_id INTEGER NOT NULL,
            FOREIGN KEY(ward_id) REFERENCES wards(id)
        );
        CREATE TABLE IF NOT EXISTS elections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            election_name TEXT NOT NULL,
            election_date TEXT,
            election_type TEXT,
            status TEXT NOT NULL DEFAULT 'Planning'
        );
        CREATE TABLE IF NOT EXISTS election_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            election_id INTEGER NOT NULL,
            polling_unit_id INTEGER NOT NULL,
            party TEXT NOT NULL,
            votes INTEGER NOT NULL CHECK(votes >= 0),
            accredited_voters INTEGER,
            registered_voters INTEGER,
            source TEXT,
            source_reference TEXT,
            verification_status TEXT NOT NULL DEFAULT 'Pending',
            received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(election_id) REFERENCES elections(id),
            FOREIGN KEY(polling_unit_id) REFERENCES polling_units(id)
        );
        CREATE TABLE IF NOT EXISTS observer_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            observer_name TEXT NOT NULL,
            observer_contact TEXT,
            polling_unit_id INTEGER,
            report_type TEXT NOT NULL,
            description TEXT NOT NULL,
            source_reference TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(polling_unit_id) REFERENCES polling_units(id)
        );
        CREATE TABLE IF NOT EXISTS anomaly_flags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            election_id INTEGER NOT NULL,
            polling_unit_id INTEGER NOT NULL,
            flag_type TEXT NOT NULL,
            details TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Needs review',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(election_id) REFERENCES elections(id),
            FOREIGN KEY(polling_unit_id) REFERENCES polling_units(id)
        );
        """)
        # Backward-compatible migration from the earlier prototype:
        # retain old tables/data; add ward_id if the old polling_units table lacks it.
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(polling_units)").fetchall()]
        if "ward_id" not in cols:
            conn.execute("ALTER TABLE polling_units ADD COLUMN ward_id INTEGER")
        # Keep legacy lga_id if present. Existing old polling-unit rows are not
        # silently deleted or assigned to invented wards.

def seed_states():
    with get_connection() as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO states(state_name) VALUES (?)",
            [(name,) for name in NIGERIAN_STATES]
        )

def rows(query, params=()):
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]

def execute(query, params=()):
    with get_connection() as conn:
        cur = conn.execute(query, params)
        return cur.lastrowid

def get_states():
    return rows("SELECT id, state_name FROM states ORDER BY state_name")

def get_lgas(state_id):
    return rows("SELECT id, lga_name FROM local_governments WHERE state_id=? ORDER BY lga_name", (state_id,))

def get_wards(lga_id):
    return rows("SELECT id, ward_name FROM wards WHERE lga_id=? ORDER BY ward_name", (lga_id,))

def get_polling_units(ward_id=None):
    q = """SELECT pu.id, pu.polling_unit_code, pu.polling_unit_name,
                  w.ward_name, l.lga_name, s.state_name
           FROM polling_units pu
           JOIN wards w ON w.id=pu.ward_id
           JOIN local_governments l ON l.id=w.lga_id
           JOIN states s ON s.id=l.state_id"""
    if ward_id is not None:
        return rows(q + " WHERE pu.ward_id=? ORDER BY pu.polling_unit_code", (ward_id,))
    return rows(q + " ORDER BY s.state_name, l.lga_name, w.ward_name, pu.polling_unit_code")

def get_elections():
    return rows("SELECT * FROM elections ORDER BY election_date DESC, id DESC")

def get_stats():
    q = {
        "states": "SELECT COUNT(*) n FROM states",
        "lgas": "SELECT COUNT(*) n FROM local_governments",
        "wards": "SELECT COUNT(*) n FROM wards",
        "polling_units": "SELECT COUNT(*) n FROM polling_units",
        "results": "SELECT COUNT(*) n FROM election_results",
        "verified": "SELECT COUNT(*) n FROM election_results WHERE verification_status='Verified'",
        "observers": "SELECT COUNT(*) n FROM observer_submissions"
    }
    out = {}
    with get_connection() as conn:
        for key, sql in q.items():
            out[key] = conn.execute(sql).fetchone()["n"]
    return out

def import_admin_csv(uploaded_file, level):
    """Import CSV rows with columns:
       LGA: state_name,lga_name
       Ward: state_name,lga_name,ward_name
       Polling unit: state_name,lga_name,ward_name,polling_unit_code,polling_unit_name
       Import only sourced, validated administrative data.
    """
    import csv, io
    text = uploaded_file.getvalue().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    required = {
        "LGA": ["state_name", "lga_name"],
        "Ward": ["state_name", "lga_name", "ward_name"],
        "Polling unit": ["state_name", "lga_name", "ward_name", "polling_unit_code", "polling_unit_name"]
    }[level]
    if not reader.fieldnames or any(c not in reader.fieldnames for c in required):
        raise ValueError("CSV is missing required columns: " + ", ".join(required))
    count = 0
    with get_connection() as conn:
        for row in reader:
            state = conn.execute("SELECT id FROM states WHERE state_name=?", (row["state_name"].strip(),)).fetchone()
            if not state:
                raise ValueError(f"Unknown state: {row['state_name']}. Register states first.")
            if level == "LGA":
                conn.execute("INSERT OR IGNORE INTO local_governments(lga_name,state_id) VALUES(?,?)",
                             (row["lga_name"].strip(), state["id"]))
            else:
                lga = conn.execute("SELECT id FROM local_governments WHERE lga_name=? AND state_id=?",
                                   (row["lga_name"].strip(), state["id"])).fetchone()
                if not lga:
                    raise ValueError(f"LGA not found: {row['lga_name']} ({row['state_name']})")
                if level == "Ward":
                    conn.execute("INSERT OR IGNORE INTO wards(ward_name,lga_id) VALUES(?,?)",
                                 (row["ward_name"].strip(), lga["id"]))
                else:
                    ward = conn.execute("SELECT id FROM wards WHERE ward_name=? AND lga_id=?",
                                        (row["ward_name"].strip(), lga["id"])).fetchone()
                    if not ward:
                        raise ValueError(f"Ward not found: {row['ward_name']} ({row['lga_name']})")
                    conn.execute("""INSERT OR IGNORE INTO polling_units
                        (polling_unit_code,polling_unit_name,ward_id) VALUES(?,?,?)""",
                        (row["polling_unit_code"].strip(), row["polling_unit_name"].strip(), ward["id"]))
            count += 1
    return count
