import re
import pytest
from app import create_app
from db import get_db


@pytest.fixture
def app(tmp_path):
    return create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'assignments.sqlite3'), 'SECRET_KEY': 'test-only'})


def post(client, path, data, token_page='/'):
    page = client.get(token_page)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page.get_data(as_text=True)).group(1)
    return client.post(path, data={**data, 'csrf_token': token})


def make_student(app, email):
    """Register and sign in a student, then give them one course. Returns (client, course_id)."""
    client = app.test_client()
    post(client, '/register', {'name': 'Student', 'email': email, 'password': 'password123'}, '/register')
    post(client, '/login', {'email': email, 'password': 'password123'}, '/login')
    with app.app_context():
        conn = get_db()
        user_id = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()['id']
        course_id = conn.execute('INSERT INTO courses(user_id, name, code) VALUES (?, ?, ?)',
                                 (user_id, 'Software Engineering', 'CSCI313')).lastrowid
        conn.commit()
    return client, course_id


def add(client, course_id, title='Lab 1', due_date='2026-12-10', status='Pending'):
    return post(client, '/assignments/new',
                {'title': title, 'course_id': str(course_id), 'due_date': due_date, 'status': status},
                '/assignments/new')


def count_assignments(app):
    with app.app_context():
        return get_db().execute('SELECT COUNT(*) FROM assignments').fetchone()[0]


def test_login_required(app):
    client = app.test_client()
    response = client.get('/assignments/')
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_add_and_view(app):
    client, course_id = make_student(app, 'a@example.com')
    assert add(client, course_id).status_code == 302
    page = client.get('/assignments/').get_data(as_text=True)
    assert 'Lab 1' in page
    assert 'CSCI313' in page
    assert '2026-12-10' in page


def test_edit(app):
    client, course_id = make_student(app, 'a@example.com')
    add(client, course_id)
    response = post(client, '/assignments/1/edit',
                    {'title': 'Lab 1 (final)', 'course_id': str(course_id), 'due_date': '2026-12-15', 'status': 'Completed'},
                    '/assignments/1/edit')
    assert response.status_code == 302
    with app.app_context():
        row = get_db().execute('SELECT * FROM assignments WHERE id = 1').fetchone()
    assert row['title'] == 'Lab 1 (final)'
    assert row['due_date'] == '2026-12-15'
    assert row['status'] == 'Completed'


def test_toggle_status(app):
    client, course_id = make_student(app, 'a@example.com')
    add(client, course_id)
    post(client, '/assignments/1/toggle', {}, '/assignments/')
    with app.app_context():
        assert get_db().execute('SELECT status FROM assignments WHERE id = 1').fetchone()['status'] == 'Completed'


def test_delete(app):
    client, course_id = make_student(app, 'a@example.com')
    add(client, course_id)
    assert post(client, '/assignments/1/delete', {}, '/assignments/').status_code == 302
    assert count_assignments(app) == 0


def test_invalid_data_rejected(app):
    client, course_id = make_student(app, 'a@example.com')
    assert b'Title is required' in add(client, course_id, title='   ').data
    assert b'valid due date' in add(client, course_id, due_date='not-a-date').data
    assert b'Status must be' in add(client, course_id, status='Done').data
    assert b'Choose one of your courses' in add(client, 999).data
    assert count_assignments(app) == 0


def test_cannot_use_another_students_course(app):
    _, other_course = make_student(app, 'b@example.com')
    client, _ = make_student(app, 'a@example.com')
    assert b'Choose one of your courses' in add(client, other_course).data
    assert count_assignments(app) == 0


def test_students_cannot_access_each_others_assignments(app):
    owner, course_id = make_student(app, 'owner@example.com')
    add(owner, course_id, title='Secret homework')
    intruder, _ = make_student(app, 'intruder@example.com')

    assert 'Secret homework' not in intruder.get('/assignments/').get_data(as_text=True)
    assert intruder.get('/assignments/1/edit').status_code == 404
    assert post(intruder, '/assignments/1/edit',
                {'title': 'Hacked', 'course_id': '1', 'due_date': '2026-12-10', 'status': 'Pending'},
                '/assignments/').status_code == 404
    assert post(intruder, '/assignments/1/toggle', {}, '/assignments/').status_code == 404
    assert post(intruder, '/assignments/1/delete', {}, '/assignments/').status_code == 404

    with app.app_context():
        row = get_db().execute('SELECT * FROM assignments WHERE id = 1').fetchone()
    assert row['title'] == 'Secret homework'
    assert row['status'] == 'Pending'


def test_csrf_required(app):
    client, course_id = make_student(app, 'a@example.com')
    response = client.post('/assignments/new',
                           data={'title': 'X', 'course_id': str(course_id), 'due_date': '2026-12-10'})
    assert response.status_code == 400
    assert count_assignments(app) == 0
    
@pytest.mark.parametrize("invalid_id", ["\u00b2", "9" * 5000])
def test_malformed_course_id(app, invalid_id):
    client, _ = make_student(app, 'a@example.com')

    response = add(client, invalid_id)

    assert response.status_code == 200
    assert b'Choose one of your courses' in response.data
    assert count_assignments(app) == 0
