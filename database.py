import sqlite3
from werkzeug.security import generate_password_hash

def create_tables():
    conn = sqlite3.connect("hostel.db")
    cursor = conn.cursor()

    # --------------------------
    # USERS TABLE (admins/students)
    # --------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT CHECK(role IN ('student', 'admin'))
        )
    """)

    # --------------------------
    # COMPLAINTS TABLE
    # --------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT,
            student_name TEXT,
            hostel TEXT,
            room_number TEXT,
            issue TEXT,
            image_path TEXT,
            status TEXT DEFAULT 'Pending',
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # --------------------------
    # FEEDBACK TABLE
    # --------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT,
            rating INTEGER,
            comments TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def add_default_admin():
    """Creates a default admin login (username: admin, password: admin123)"""
    conn = sqlite3.connect("hostel.db")
    cursor = conn.cursor()

    # Check if admin already exists
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if cursor.fetchone() is None:
        hashed_pw = generate_password_hash("admin123")
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                       ("admin", hashed_pw, "admin"))
        conn.commit()

    conn.close()


def add_admin_user(username, password):
    """Add a new admin user (username: xyz, password: 1234567890)"""
    conn = sqlite3.connect("hostel.db")
    cursor = conn.cursor()

    # Check if user already exists
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    if cursor.fetchone() is None:
        hashed_pw = generate_password_hash(password)
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                       (username, hashed_pw, "admin"))
        conn.commit()

    conn.close()


if __name__ == "__main__":
    create_tables()
    add_default_admin()
    add_admin_user("xyz", "1234567890")
    print("Database created successfully!")