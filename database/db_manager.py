import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "attendance.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Tabloları silmeden sadece yoksa oluştur (Kalıcı Yapı)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_number TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS rfid_cards (
        card_id INTEGER PRIMARY KEY AUTOINCREMENT,
        card_uid TEXT UNIQUE NOT NULL,
        student_id INTEGER NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        course_id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_code TEXT UNIQUE NOT NULL,
        course_name TEXT NOT NULL,
        term TEXT NOT NULL,
        total_weeks INTEGER DEFAULT 14
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS course_enrollments (
        enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        UNIQUE(course_id, student_id),
        FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance_sessions (
        session_id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER NOT NULL,
        week_number INTEGER NOT NULL,
        session_date DATE NOT NULL,
        is_finalized INTEGER DEFAULT 0,
        FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance_records (
        record_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        scan_timestamp TIMESTAMP NOT NULL,
        status TEXT CHECK(status IN ('PRESENT', 'ABSENT', 'EXCUSED')) DEFAULT 'PRESENT',
        is_manual INTEGER DEFAULT 0,
        UNIQUE(session_id, student_id),
        FOREIGN KEY (session_id) REFERENCES attendance_sessions(session_id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    );
    """)

    conn.commit()
    conn.close()
    if not os.path.exists(DB_PATH + ".seeded"):
        seed_data()
        with open(DB_PATH + ".seeded", "w", encoding="utf-8") as marker:
            marker.write("demo seed initialized\n")

def seed_data():
    conn = get_connection()
    cursor = conn.cursor()

    students_data = [
        ('DEMO001', 'Demo Student 01', 'DE AD BE 01'),
        ('DEMO002', 'Demo Student 02', 'DE AD BE 02'),
        ('DEMO003', 'Demo Student 03', 'DE AD BE 03'),
        ('DEMO004', 'Demo Student 04', 'DE AD BE 04'),
        ('DEMO005', 'Demo Student 05', None),
        ('DEMO006', 'Demo Student 06', None),
        ('DEMO007', 'Demo Student 07', None),
        ('DEMO008', 'Demo Student 08', None),
        ('DEMO009', 'Demo Student 09', None),
        ('DEMO010', 'Demo Student 10', None),
    ]

    for std_num, name, uid in students_data:
        cursor.execute("INSERT OR IGNORE INTO students (student_number, full_name) VALUES (?, ?)", (std_num, name))
        cursor.execute("SELECT student_id FROM students WHERE student_number = ?", (std_num,))
        std_id = cursor.fetchone()[0]
        if uid:
            cursor.execute("INSERT OR IGNORE INTO rfid_cards (card_uid, student_id) VALUES (?, ?)", (uid, std_id))

    courses_data = [
        (1, "CENG101", "Introduction to Computer Engineering", "Fall 2026"),
        (2, "SE204", "Software Architecture & Design", "Fall 2026"),
        (3, "EEE310", "Embedded Systems & Microcontrollers", "Fall 2026"),
        (4, "AI402", "Artificial Intelligence & Machine Learning", "Fall 2026"),
        (5, "CYB305", "Cybersecurity & Network Fundamentals", "Fall 2026")
    ]

    for c_id, code, name, term in courses_data:
        cursor.execute("INSERT OR IGNORE INTO courses (course_id, course_code, course_name, term) VALUES (?, ?, ?, ?)", (c_id, code, name, term))

    cursor.execute("SELECT student_number, student_id FROM students")
    std_ids = dict(cursor.fetchall())

    for sid in std_ids.values():
        cursor.execute("INSERT OR IGNORE INTO course_enrollments (course_id, student_id) VALUES (1, ?)", (sid,))
        cursor.execute("INSERT OR IGNORE INTO course_enrollments (course_id, student_id) VALUES (5, ?)", (sid,))

    for num in ["DEMO001", "DEMO002", "DEMO003", "DEMO005", "DEMO006", "DEMO007"]:
        if num in std_ids:
            cursor.execute("INSERT OR IGNORE INTO course_enrollments (course_id, student_id) VALUES (2, ?)", (std_ids[num],))

    for num in ["DEMO001", "DEMO004", "DEMO008", "DEMO009", "DEMO010"]:
        if num in std_ids:
            cursor.execute("INSERT OR IGNORE INTO course_enrollments (course_id, student_id) VALUES (3, ?)", (std_ids[num],))

    for num in ["DEMO002", "DEMO003", "DEMO004", "DEMO005", "DEMO008", "DEMO010"]:
        if num in std_ids:
            cursor.execute("INSERT OR IGNORE INTO course_enrollments (course_id, student_id) VALUES (4, ?)", (std_ids[num],))

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Persistent Database Ready!")