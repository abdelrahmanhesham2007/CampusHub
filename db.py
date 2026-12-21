import sqlite3
from pathlib import Path
from flask import current_app, g


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


def close_db(error=None):
    connection = g.pop('db', None)
    if connection is not None:
        connection.close()


def init_db():
    schema = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
    db = get_db()
    db.executescript(schema)
    # The role column marks a completed Phase 1 upgrade. Run it only once.
    with db:
        db.execute("BEGIN IMMEDIATE")
        if 'role' not in {row['name'] for row in db.execute('PRAGMA table_info(users)')}:
            db.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL "
                       "DEFAULT 'student' CHECK(role IN ('student', 'admin'))")
            db.execute("INSERT INTO enrollments SELECT user_id, id FROM courses")
            db.execute("INSERT INTO completions SELECT c.user_id, a.id FROM assignments a "
                       "JOIN courses c ON c.id = a.course_id WHERE a.status = 'Completed'")

        columns = db.execute("PRAGMA table_info(enrollment_requests)")
        if 'status' not in {row['name'] for row in columns}:
            db.execute("ALTER TABLE enrollment_requests ADD COLUMN status TEXT NOT NULL "
                       "DEFAULT 'pending' CHECK(status IN ('pending', 'declined'))")


def init_app(app):
    app.teardown_appcontext(close_db)
