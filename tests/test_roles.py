import sqlite3
from app import create_app
from db import get_db, init_db


def test_upgrade_preserves_private_progress_once(tmp_path):
    path = str(tmp_path / 'old.db')
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, email TEXT, password_hash TEXT);
            CREATE TABLE courses(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, code TEXT);
            CREATE TABLE assignments(id INTEGER PRIMARY KEY, course_id INTEGER, title TEXT, due_date TEXT, status TEXT);
            INSERT INTO users VALUES(7,'Old','old@example.org','hash');
            INSERT INTO courses VALUES(8,7,'Private','DB');
            INSERT INTO assignments VALUES(9,8,'Lab','2026-12-20','Completed');
        """)
    app = create_app({'DATABASE': path, 'TESTING': True})
    with app.app_context():
        db = get_db()
        assert db.execute('SELECT role FROM users').fetchone()[0] == 'student'
        assert tuple(db.execute('SELECT * FROM enrollments').fetchone()) == (7, 8)
        assert tuple(db.execute('SELECT * FROM completions').fetchone()) == (7, 9)
        db.execute('DELETE FROM completions')
        db.commit()
        init_db()
        assert not db.execute('SELECT * FROM completions').fetchall()


def test_signup_cannot_choose_admin(tmp_path):
    app = create_app({'DATABASE': str(tmp_path / 'test.db'), 'TESTING': True,
                      'WTF_CSRF_ENABLED': False})
    client = app.test_client()
    client.post('/register', data=dict(name='Student', email='s@example.org',
                                       password='long-password', role='admin'))
    assert b'Student (student)' in client.get('/').data


def test_admin_command(tmp_path):
    app = create_app({'DATABASE': str(tmp_path / 'test.db'), 'TESTING': True})
    runner = app.test_cli_runner()
    args = ['auth', 'create-admin', 'admin@example.org']
    passwords = 'long-password\nlong-password\n'
    result = runner.invoke(args=args, input=passwords)
    assert result.exit_code == 0, result.output
    assert runner.invoke(args=args, input=passwords).exit_code != 0
    with app.app_context():
        assert get_db().execute('SELECT role FROM users').fetchone()[0] == 'admin'
