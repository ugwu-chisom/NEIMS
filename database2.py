import sqlite3

DATABASE_NAME = "neims_2027.db"


# 1. CONNECT TO DATABASE
def connect_db():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# 2. NIGERIA'S 36 STATES AND FCT
NIGERIAN_STATES = [
    "Abia", "Adamawa", "Akwa Ibom", "Anambra",
    "Bauchi", "Bayelsa", "Benue", "Borno",
    "Cross River", "Delta", "Ebonyi", "Edo",
    "Ekiti", "Enugu", "Gombe", "Imo",
    "Jigawa", "Kaduna", "Kano", "Katsina",
    "Kebbi", "Kogi", "Kwara", "Lagos",
    "Nasarawa", "Niger", "Ogun", "Ondo",
    "Osun", "Oyo", "Plateau", "Rivers",
    "Sokoto", "Taraba", "Yobe", "Zamfara",
    "Federal Capital Territory"
]


# 3. CREATE DATABASE TABLES
def create_tables():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS states (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            state_name TEXT UNIQUE NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS local_governments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lga_name TEXT NOT NULL,
            state_id INTEGER NOT NULL,
            FOREIGN KEY (state_id) REFERENCES states(id),
            UNIQUE (lga_name, state_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ward_name TEXT NOT NULL,
            lga_id INTEGER NOT NULL,
            FOREIGN KEY (lga_id) REFERENCES local_governments(id),
            UNIQUE (ward_name, lga_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS polling_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            polling_unit_code TEXT UNIQUE NOT NULL,
            polling_unit_name TEXT,
            ward_id INTEGER,
            FOREIGN KEY (ward_id) REFERENCES wards(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS election_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            polling_unit_id INTEGER,
            party TEXT NOT NULL,
            votes INTEGER NOT NULL,
            source TEXT,
            verification_status TEXT DEFAULT 'Pending',
            date_received TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (polling_unit_id)
                REFERENCES polling_units(id)
        )
    """)

    # Add ward_id to an existing polling_units table if missing.
    # This preserves the existing table and its records.
    cursor.execute("PRAGMA table_info(polling_units)")
    columns = [column[1] for column in cursor.fetchall()]

    if "ward_id" not in columns:
        cursor.execute("""
            ALTER TABLE polling_units
            ADD COLUMN ward_id INTEGER REFERENCES wards(id)
        """)

    conn.commit()
    conn.close()


# 4. REGISTER ALL NIGERIAN STATES
def seed_states():
    conn = connect_db()
    cursor = conn.cursor()

    for state in NIGERIAN_STATES:
        cursor.execute("""
            INSERT OR IGNORE INTO states (state_name)
            VALUES (?)
        """, (state,))

    conn.commit()
    conn.close()


# 5. GET ALL STATES
def get_states():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT state_name
        FROM states
        ORDER BY state_name
    """)

    states = [row[0] for row in cursor.fetchall()]
    conn.close()

    return states


# 6. GET LGAs FOR A SELECTED STATE
def get_lgas(state_name):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT local_governments.lga_name
        FROM local_governments
        JOIN states
        ON local_governments.state_id = states.id
        WHERE states.state_name = ?
        ORDER BY local_governments.lga_name
    """, (state_name,))

    lgas = [row[0] for row in cursor.fetchall()]
    conn.close()

    return lgas


# 7. GET WARDS FOR A SELECTED LGA
def get_wards(lga_name):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT wards.ward_name
        FROM wards
        JOIN local_governments
        ON wards.lga_id = local_governments.id
        WHERE local_governments.lga_name = ?
        ORDER BY wards.ward_name
    """, (lga_name,))

    wards = [row[0] for row in cursor.fetchall()]
    conn.close()

    return wards


# 8. INITIALIZE DATABASE
if __name__ == "__main__":
    create_tables()
    seed_states()

    print("NEIMS national database initialized successfully!")
    print("36 states and FCT registered.")
