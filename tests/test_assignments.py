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


def make_admin(app, email, code='CSCI313'):
    """Create an admin, then give them one course. Returns (client, course_id)."""
    client = app.test_client()
    post(client, '/register', {'name': 'Student', 'email': email, 'password': 'password123'}, '/register')
    with app.app_context():
        conn = get_db()
        user_id = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()['id']
        conn.execute("UPDATE users SET role = 'admin' WHERE id = ?", (user_id,))
        course_id = conn.execute('INSERT INTO courses(user_id, name, code) VALUES (?, ?, ?)',
                                 (user_id, 'Software Engineering', code)).lastrowid
        conn.commit()
    return client, course_id


def add(client, course_id, title='Lab 1', due_date='2026-12-10'):
    return post(client, '/assignments/new',
                {'title': title, 'course_id': str(course_id), 'due_date': due_date},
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
    client, course_id = make_admin(app, 'a@example.com')
    assert add(client, course_id).status_code == 302
    page = client.get('/assignments/').get_data(as_text=True)
    assert 'Lab 1' in page
    assert 'CSCI313' in page
    assert '2026-12-10' in page


def test_edit(app):
    client, course_id = make_admin(app, 'a@example.com')
    add(client, course_id)
    response = post(client, '/assignments/1/edit',
                    {'title': 'Lab 1 (final)', 'course_id': str(course_id), 'due_date': '2026-12-15', 'status': 'Completed'},
                    '/assignments/1/edit')
    assert response.status_code == 302
    with app.app_context():
        row = get_db().execute('SELECT * FROM assignments WHERE id = 1').fetchone()
    assert row['title'] == 'Lab 1 (final)'
    assert row['due_date'] == '2026-12-15'
    assert row['status'] == 'Pending'


def student(app, email, course_id=None):
    client = app.test_client()
    post(client, '/register', dict(name='Reader', email=email, password='password123'), '/register')
    if course_id:
        with app.app_context():
            with get_db() as db:
                db.execute("INSERT INTO enrollments SELECT id, ? FROM users WHERE email = ?",
                           (course_id, email))
    return client


def test_toggle_status(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course)
    a = student(app, 'a@example.com', course)
    b = student(app, 'b@example.com', course)
    assert post(a, '/assignments/1/toggle', {'student_id': 3}).status_code == 302
    assert b'Completed' in a.get('/assignments/').data
    assert b'Pending' in b.get('/assignments/').data
    post(a, '/assignments/1/toggle', {})
    assert b'Pending' in a.get('/assignments/').data


def test_student_cannot_manage_or_access_unenrolled_work(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course)
    outsider = student(app, 'outside@example.com')
    assert b'Lab 1' not in outsider.get('/assignments/').data
    assert post(outsider, '/assignments/1/toggle', {}).status_code == 404
    reader = student(app, 'reader@example.com', course)
    page = reader.get('/assignments/').data
    assert b'Lab 1' in page
    assert all(label not in page for label in (b'Add assignment', b'Edit', b'Delete'))
    for path in ('new', '1/edit', '1/delete'):
        assert post(reader, '/assignments/' + path, {}).status_code == 403
    for path in ('new', '1/edit'):
        assert reader.get('/assignments/' + path).status_code == 403
    assert count_assignments(app) == 1


def test_delete(app):
    client, course_id = make_admin(app, 'a@example.com')
    add(client, course_id)
    assert post(client, '/assignments/1/delete', {}, '/assignments/').status_code == 302
    assert count_assignments(app) == 0


def test_invalid_data_rejected(app):
    client, course_id = make_admin(app, 'a@example.com')
    assert b'Title is required' in add(client, course_id, title='   ').data
    assert b'valid due date' in add(client, course_id, due_date='not-a-date').data
    assert b'Choose one of your courses' in add(client, 999).data
    assert count_assignments(app) == 0


def test_cannot_use_another_admins_course(app):
    _, other_course = make_admin(app, 'b@example.com', 'CSCI314')
    client, _ = make_admin(app, 'a@example.com')
    assert b'Choose one of your courses' in add(client, other_course).data
    assert count_assignments(app) == 0


def test_admins_cannot_access_each_others_assignments(app):
    owner, course_id = make_admin(app, 'owner@example.com')
    add(owner, course_id, title='Secret homework')
    intruder, _ = make_admin(app, 'intruder@example.com', 'CSCI314')

    assert 'Secret homework' not in intruder.get('/assignments/').get_data(as_text=True)
    assert intruder.get('/assignments/1/edit').status_code == 404
    assert post(intruder, '/assignments/1/edit',
                {'title': 'Hacked', 'course_id': '1', 'due_date': '2026-12-10', 'status': 'Pending'},
                '/assignments/').status_code == 404
    assert post(intruder, '/assignments/1/toggle', {}, '/assignments/').status_code == 403
    assert post(intruder, '/assignments/1/delete', {}, '/assignments/').status_code == 404

    with app.app_context():
        row = get_db().execute('SELECT * FROM assignments WHERE id = 1').fetchone()
    assert row['title'] == 'Secret homework'
    assert row['status'] == 'Pending'


def test_csrf_required(app):
    client, course_id = make_admin(app, 'a@example.com')
    response = client.post('/assignments/new',
                           data={'title': 'X', 'course_id': str(course_id), 'due_date': '2026-12-10'})
    assert response.status_code == 400
    assert count_assignments(app) == 0
    
@pytest.mark.parametrize("invalid_id", ["\u00b2", "9" * 5000])
def test_malformed_course_id(app, invalid_id):
    client, _ = make_admin(app, 'a@example.com')

    response = add(client, invalid_id)

    assert response.status_code == 200
    assert b'Choose one of your courses' in response.data
    assert count_assignments(app) == 0


def test_filter_is_personal(app):
    admin, course = make_admin(app, 'admin@example.org')
    add(admin, course, title='Finished lab')
    add(admin, course, title='New lab')
    a = student(app, 'one@example.org', course)
    b = student(app, 'two@example.org', course)
    post(a, '/assignments/1/toggle', {})
    done = a.get('/assignments/?status=Completed').data
    pending = a.get('/assignments/?status=Pending').data
    assert b'Finished lab' in done and b'New lab' not in done
    assert b'New lab' in pending and b'Finished lab' not in pending
    assert b'No matching' in b.get('/assignments/?status=Completed').data
    assert b'Finished lab' in a.get('/assignments/?status=unknown').data
    assert b'Assignment status' not in admin.get('/assignments/').data


def test_overdue_excludes_today_and_completed_work(app):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo('Africa/Cairo')).date()
    admin, course = make_admin(app, 'admin@example.org')
    add(admin, course, 'Late lab', (today - timedelta(days=1)).isoformat())
    add(admin, course, 'Today lab', today.isoformat())
    add(admin, course, 'Future lab', (today + timedelta(days=1)).isoformat())
    path = '/assignments/overdue'
    assert admin.get(path).status_code == 403
    assert app.test_client().get(path).location == '/login'
    assert b'Late lab' not in student(app, 'outside@example.org').get(path).data
    reader = student(app, 'reader@example.org', course)
    page = reader.get(path).data
    assert b'Late lab' in page and b'Today lab' not in page and b'Future lab' not in page
    post(reader, '/assignments/1/toggle', {})
    assert b'No overdue assignments' in reader.get(path).data
