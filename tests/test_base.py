import sqlite3
import pytest
from app import create_app
from db import get_db


@pytest.fixture
def app(tmp_path):
    return create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'test.sqlite3'), 'SECRET_KEY': 'test-only'})


def test_home(app):
    response = app.test_client().get('/')
    assert response.status_code == 200
    assert b'CampusHub' in response.data


def test_schema_and_constraints(app):
    with app.app_context():
        conn = get_db()
        conn.execute('INSERT INTO users(name,email,password_hash) VALUES (?,?,?)', ('Test', 'test@example.com', 'fake-test-hash'))
        conn.execute('INSERT INTO courses(user_id,name,code) VALUES (1,?,?)', ('Software Engineering', 'CSCI313'))
        conn.execute('INSERT INTO assignments(course_id,title,due_date) VALUES (1,?,?)', ('Demo', '2026-12-01'))
        assert conn.execute('SELECT status FROM assignments').fetchone()['status'] == 'Pending'
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute('INSERT INTO courses(user_id,name,code) VALUES (999,?,?)', ('Invalid', 'X'))
        conn.execute('DELETE FROM courses WHERE id=1')
        assert conn.execute('SELECT COUNT(*) FROM assignments').fetchone()[0] == 0
