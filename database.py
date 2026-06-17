import sqlite3
import os

def get_db():
    """Get SQLite database connection"""
    if not os.path.exists('database'):
        os.makedirs('database')

    conn = sqlite3.connect('database/attendance.db')
    cursor = conn.cursor()

    # Attendance table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id TEXT NOT NULL,
            date DATE NOT NULL,
            time TIME NOT NULL,
            status TEXT DEFAULT 'Present',
            emotion TEXT DEFAULT '',
            is_late INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Audit log table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            target TEXT NOT NULL,
            performed_by TEXT DEFAULT 'admin',
            details TEXT DEFAULT '',
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Spoof attempts table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS spoof_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id TEXT DEFAULT 'Unknown',
            snapshot_path TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Settings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    ''')

    # Insert default settings if not present
    defaults = [
        ('admin_password', 'admin123'),
        ('work_start_time', '09:00'),
        ('theme', 'light'),
        ('voice_enabled', '1'),
        ('emotion_enabled', '0'),
        ('camera_index', '0'),
    ]
    for key, value in defaults:
        cursor.execute('INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)', (key, value))

    # Migrate: add missing columns to existing attendance tables
    existing_cols = [row[1] for row in cursor.execute("PRAGMA table_info(attendance)").fetchall()]
    if 'emotion' not in existing_cols:
        cursor.execute("ALTER TABLE attendance ADD COLUMN emotion TEXT DEFAULT ''")
    if 'is_late' not in existing_cols:
        cursor.execute("ALTER TABLE attendance ADD COLUMN is_late INTEGER DEFAULT 0")

    conn.commit()
    return conn


def get_setting(key, default=''):
    """Read a single setting value"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM settings WHERE key=?', (key,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else default
    except Exception:
        return default


def set_setting(key, value):
    """Write a setting value"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, str(value)))
        conn.commit()
        conn.close()
    except Exception:
        pass


def write_audit_log(action, target, performed_by='admin', details=''):
    """Write an entry to the audit log"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO audit_log (action, target, performed_by, details) VALUES (?, ?, ?, ?)',
            (action, target, performed_by, details)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def save_spoof_attempt(snapshot_path, emp_id='Unknown'):
    """Record a failed liveness check"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO spoof_attempts (emp_id, snapshot_path) VALUES (?, ?)',
            (emp_id, snapshot_path)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass
