import sqlite3

import pytest
from app import create_app
from db import get_db


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "courses.sqlite3"),
        "SECRET_KEY": "test-key",
        "WTF_CSRF_ENABLED": False
    })

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO users (id, name, email, password_hash) "
            "VALUES (1, 'Test Student', 'test@example.com', 'test')"
        )
        db.execute("UPDATE users SET role = 'admin' WHERE id = 1")
        db.commit()

    return app


@pytest.fixture
def client(app):
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1

    return client


def test_add_course(client):
    response = client.post("/courses/add", data={
        "name": "Software Engineering",
        "code": "CSCI313"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Software Engineering" in response.data


def test_duplicate_course(client):
    data = {"name": "Software Engineering", "code": "CSCI313"}

    client.post("/courses/add", data=data)

    response = client.post(
        "/courses/add", data=data, follow_redirects=True
    )

    assert b"Course code already exists." in response.data


def test_edit_course(client):
    client.post("/courses/add", data={
        "name": "Software Engineering",
        "code": "CSCI313"
    })

    response = client.post("/courses/1/edit", data={
        "name": "Advanced Software Engineering",
        "code": "CSCI313"
    }, follow_redirects=True)

    assert b"Course updated successfully." in response.data
    assert b"Advanced Software Engineering" in response.data


def test_delete_course(client, app):
    client.post("/courses/add", data={
        "name": "Database Systems",
        "code": "DB101"
    })

    response = client.post(
        "/courses/1/delete", follow_redirects=True
    )

    assert b"Course deleted successfully." in response.data

    with app.app_context():
        assert get_db().execute(
            "SELECT COUNT(*) FROM courses"
        ).fetchone()[0] == 0


def test_login_required(app):
    client = app.test_client()
    response = client.get("/courses/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_course_ownership(client, app):
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO users(id,name,email,password_hash) VALUES "
            "(2, 'Other Student', 'other@example.com', 'test')"
        )
        db.execute(
            "INSERT INTO courses VALUES "
            "(10, 2, 'Private Course', 'PRIVATE101')"
        )
        db.commit()

    assert b"Private Course" not in client.get("/courses/").data

    client.post("/courses/10/edit", data={
        "name": "Changed",
        "code": "CHANGED"
    })
    client.post("/courses/10/delete")

    with app.app_context():
        course = get_db().execute(
            "SELECT * FROM courses WHERE id = 10"
        ).fetchone()

        assert course is not None
        assert course["name"] == "Private Course"


def test_student_read_only_even_with_direct_requests(client, app):
    client.post('/courses/add', data={'name': 'Algorithms', 'code': 'CS1'})
    assert b'Add New Course' in client.get('/courses/add').data
    assert b'Add New Course' not in client.get('/courses/').data
    with app.app_context():
        with get_db() as db:
            db.execute("INSERT INTO users VALUES(2,'Reader','r@example.org','hash','student')")
            db.execute('INSERT INTO enrollments VALUES(2,1)')
    student = app.test_client()
    with student.session_transaction() as session:
        session['user_id'] = 2
    page = student.get('/courses/').data
    assert b'Algorithms' in page
    assert all(label not in page for label in (b'Add Course', b'Save Changes', b'Delete Course'))
    assert student.get('/courses/add').status_code == 403
    for path in ('add', '1/edit', '1/delete'):
        assert student.post('/courses/' + path, data=dict(name='X', code='X')).status_code == 403
    assert b'Algorithms' in client.get('/courses/').data


@pytest.fixture
def other_admin(app):
    with app.app_context():
        with get_db() as db:
            db.execute("INSERT INTO users VALUES(2,'Other','other@example.org','hash','admin')")
    other = app.test_client()
    with other.session_transaction() as session:
        session['user_id'] = 2
    return other


def test_code_unique_across_admins(client, other_admin, app):
    client.post('/courses/add', data=dict(name='Software', code='CSCI313'))
    response = other_admin.post('/courses/add', data=dict(name='Different', code=' csci313 '),
                                follow_redirects=True)
    assert b'Course code already exists.' in response.data
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM courses').fetchone()[0] == 1


def test_edit_cannot_take_another_admins_code(client, other_admin, app):
    client.post('/courses/add', data=dict(name='Software', code='CSCI313'))
    other_admin.post('/courses/add', data=dict(name='Database', code='DB101'))
    response = other_admin.post('/courses/2/edit', data=dict(name='Changed', code='csci313'),
                                follow_redirects=True)
    assert b'Course code already exists.' in response.data
    with app.app_context():
        row = get_db().execute('SELECT name, code FROM courses WHERE id = 2').fetchone()
        assert tuple(row) == ('Database', 'DB101')
    response = other_admin.post('/courses/2/edit', data=dict(name='Advanced', code=' db101 '),
                                follow_redirects=True)
    assert b'Course updated successfully.' in response.data


def test_upgrade_keeps_legacy_duplicates_but_blocks_new_ones(tmp_path):
    path = str(tmp_path / 'legacy.db')
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, email TEXT, password_hash TEXT);
            CREATE TABLE courses(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, code TEXT);
            INSERT INTO users VALUES(1,'First','one@example.org','hash'),(2,'Second','two@example.org','hash');
            INSERT INTO courses VALUES(1,1,'First','csci313'),(2,2,'Second','CSCI313');
        """)
    app = create_app({'TESTING': True, 'DATABASE': path})
    with app.app_context():
        db = get_db()
        assert db.execute('SELECT COUNT(*) FROM enrollments').fetchone()[0] == 2
        with pytest.raises(sqlite3.IntegrityError, match='Course code already exists'):
            db.execute("INSERT INTO courses VALUES(3,1,'New',' CsCi313 ')")
        db.execute("UPDATE courses SET code='CSCI314' WHERE id=2")
        assert db.execute('SELECT COUNT(*) FROM courses').fetchone()[0] == 2


def test_search_name_code_and_reset(client, other_admin):
    client.post('/courses/add', data=dict(name='Software Engineering', code='CSCI313'))
    client.post('/courses/add', data=dict(name='Databases', code='DB101'))
    for q in (' sOfTwAre ', 'ci31'):
        page = client.get('/courses/', query_string={'q': q}).data
        assert b'Software Engineering' in page and b'Databases' not in page
    assert b'No matching courses' in client.get('/courses/?q=%25').data
    assert b'Databases' in client.get('/courses/?q=').data
    assert b'Software Engineering' not in other_admin.get('/courses/?q=CSCI').data


def test_sort_with_search_and_unknown_order(client):
    for name, code in [('Web course','A1'), ('data course','Z2'), ('Physics','P3')]:
        client.post('/courses/add', data=dict(name=name, code=code))
    for sort in ('asc', 'desc', 'invalid'):
        page = client.get('/courses/?q=course&sort=' + sort).data
        assert b'Physics' not in page
        assert (page.index(b'data course') < page.index(b'Web course')) == (sort == 'asc')
