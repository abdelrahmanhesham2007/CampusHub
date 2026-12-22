import re
from datetime import date, timedelta
import pytest
from app import create_app
from assignments import cairo_today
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


def test_filter_shows_only_chosen_status(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, title='Essay')
    add(admin, course, title='Quiz')
    reader = student(app, 'reader@example.com', course)
    post(reader, '/assignments/1/toggle', {})

    completed = reader.get('/assignments/?status=Completed').data
    assert b'Essay' in completed and b'Quiz' not in completed
    pending = reader.get('/assignments/?status=Pending').data
    assert b'Quiz' in pending and b'Essay' not in pending


def test_unknown_filter_shows_everything(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, title='Essay')
    reader = student(app, 'reader@example.com', course)
    assert b'Essay' in reader.get('/assignments/?status=banana').data


def test_filter_is_separate_for_each_student(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, title='Essay')
    first = student(app, 'first@example.com', course)
    second = student(app, 'second@example.com', course)
    post(first, '/assignments/1/toggle', {})
    assert b'Essay' in first.get('/assignments/?status=Completed').data
    assert b'No completed assignments' in second.get('/assignments/?status=Completed').data


def test_admin_does_not_get_the_filter(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, title='Essay')
    page = admin.get('/assignments/?status=Completed').data
    assert b'Essay' in page and b'Filter by status' not in page


def day(offset):
    """A date relative to today in Cairo: -1 is yesterday, 1 is tomorrow."""
    return (date.fromisoformat(cairo_today()) + timedelta(days=offset)).isoformat()


def test_overdue_lists_only_past_dates(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, title='Yesterday task', due_date=day(-1))
    add(admin, course, title='Today task', due_date=day(0))
    add(admin, course, title='Tomorrow task', due_date=day(1))
    reader = student(app, 'reader@example.com', course)
    page = reader.get('/assignments/overdue').data
    assert b'Yesterday task' in page
    assert b'Today task' not in page
    assert b'Tomorrow task' not in page


def test_completed_work_leaves_only_that_students_overdue_list(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, title='Late essay', due_date=day(-1))
    first = student(app, 'first@example.com', course)
    second = student(app, 'second@example.com', course)
    post(first, '/assignments/1/toggle', {})
    assert b'Nothing overdue' in first.get('/assignments/overdue').data
    assert b'Late essay' in second.get('/assignments/overdue').data


def test_overdue_access_rules(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, title='Late essay', due_date=day(-1))
    assert admin.get('/assignments/overdue').status_code == 403
    assert '/login' in app.test_client().get('/assignments/overdue').headers['Location']
    outsider = student(app, 'outsider@example.com')
    assert b'Late essay' not in outsider.get('/assignments/overdue').data


def test_due_date_is_saved_in_one_format(app):
    admin, course = make_admin(app, 'admin@example.com')
    add(admin, course, due_date='20261210')
    assert b'2026-12-10' in admin.get('/assignments/').data