
import sqlite3

# Connect to the NEIMS database
def connect_db():
    conn = sqlite3.connect("neims_2027.db")
    return conn


# Create the required database tables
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
            state_id INTEGER,
            FOREIGN KEY (state_id) REFERENCES states(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS polling_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            polling_unit_code TEXT UNIQUE NOT NULL,
            polling_unit_name TEXT,
            lga_id INTEGER,
            FOREIGN KEY (lga_id) REFERENCES local_governments(id)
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
            FOREIGN KEY (polling_unit_id) REFERENCES polling_units(id)
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print("NEIMS database created successfully!")
