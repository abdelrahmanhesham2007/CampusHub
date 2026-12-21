import re
import pytest
from app import create_app
from db import get_db


def submit(client, path, **data):
    page = client.get('/')
    token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)[1].decode()
    return client.post(path, data={**data, 'csrf_token': token})


@pytest.fixture
def setup(tmp_path):
    app = create_app(dict(TESTING=True, DATABASE=str(tmp_path / 'demo.db')))
    admin = app.test_client()
    result = app.test_cli_runner().invoke(
        args=['auth', 'create-admin', 'admin@example.org'],
        input='password123\npassword123\n')
    assert result.exit_code == 0
    assert admin.post('/login', data={
        'email': 'admin@example.org', 'password': 'password123',
        'csrf_token': re.search(rb'name="csrf_token" value="([^"]+)"',
                                admin.get('/login').data)[1].decode()
    }).status_code == 302
    assert submit(admin, '/courses/add', name='Databases', code='DB101').status_code == 302
    assert submit(admin, '/assignments/new', course_id='1', title='SQL Lab',
                  due_date='2027-01-01').status_code == 302
    student = app.test_client()
    token = re.search(rb'name="csrf_token" value="([^"]+)"', student.get('/register').data)
    assert student.post('/register', data=dict(
        csrf_token=token[1].decode(), name='Sam', email='sam@example.org',
        password='password123')).status_code == 302
    return app, admin, student


def test_enrollment_lifecycle(setup):
    app, admin, student = setup
    assert b'Browse courses' in student.get('/courses/').data
    assert b'Databases' in student.get('/courses/available').data
    assert student.post('/courses/1/request').status_code == 400
    assert submit(student, '/courses/1/request', student_id='1').status_code == 302
    assert submit(student, '/courses/1/request').status_code == 409
    assert b'Pending approval' in student.get('/courses/available').data
    assert b'Databases' not in student.get('/courses/').data
    assert b'SQL Lab' not in student.get('/assignments/').data
    assert submit(student, '/assignments/1/toggle').status_code == 404
    assert student.get('/courses/requests').status_code == 403
    assert submit(student, '/courses/1/approve/2').status_code == 403
    assert b'sam@example.org' in admin.get('/courses/requests').data
    assert admin.post('/courses/1/approve/2').status_code == 400
    assert submit(admin, '/courses/1/approve/2').status_code == 302
    assert submit(admin, '/courses/1/approve/2').status_code == 404
    assert b'No pending requests' in admin.get('/courses/requests').data
    assert b'Databases' in student.get('/courses/').data
    assert b'Databases' not in student.get('/courses/available').data
    assert submit(student, '/courses/1/request').status_code == 409
    assert b'SQL Lab' in student.get('/assignments/').data
    assert submit(student, '/assignments/1/toggle').status_code == 302
    assert b'Completed' in student.get('/assignments/').data
    submit(admin, '/courses/1/delete')
    with app.app_context():
        for table in ('completions', 'assignments', 'enrollments'):
            assert not get_db().execute('SELECT * FROM ' + table).fetchall()


def test_only_course_admin_can_approve(setup):
    app, admin, student = setup
    assert submit(admin, '/courses/1/approve/2').status_code == 404
    submit(student, '/courses/1/request')
    with app.app_context():
        with get_db() as db:
            db.execute("INSERT INTO users VALUES(3,'Other','other@example.org','hash','admin')")
            db.execute("INSERT INTO courses VALUES(2,2,'Legacy','OLD')")
    other = app.test_client()
    with other.session_transaction() as session:
        session['user_id'] = 3
    assert b'sam@example.org' not in other.get('/courses/requests').data
    assert submit(other, '/courses/1/approve/2').status_code == 404
    assert b'sam@example.org' in admin.get('/courses/requests').data
    assert b'Legacy' not in student.get('/courses/available').data
    assert submit(student, '/courses/2/request').status_code == 409
    submit(admin, '/courses/1/delete')
    with app.app_context():
        assert not get_db().execute('SELECT * FROM enrollment_requests').fetchall()


def test_upgrade_preserves_pending_request(setup):
    from db import init_db
    app, admin, student = setup
    with app.app_context():
        db = get_db()
        db.executescript("""
            DROP TABLE enrollment_requests;
            CREATE TABLE enrollment_requests(student_id INTEGER, course_id INTEGER,
                                              PRIMARY KEY(student_id, course_id));
            INSERT INTO enrollment_requests VALUES(2,1);
        """)
        init_db()
        init_db()
    assert b'Sam' in admin.get('/courses/requests').data
    assert b'Pending approval' in student.get('/courses/available').data


def test_decline_blocks_stale_approval(setup):
    app, admin, student = setup
    submit(student, '/courses/1/request')
    path = '/courses/1/decline/2'
    assert student.get('/courses/requests').status_code == 403
    assert submit(student, path).status_code == 403
    assert admin.post(path).status_code == 400
    assert b'Decline' in admin.get('/courses/requests').data
    assert submit(admin, path).status_code == 302
    assert submit(admin, path).status_code == 404
    assert submit(admin, '/courses/1/approve/2').status_code == 404
    assert b'No pending requests' in admin.get('/courses/requests').data
    assert b'Declined' in student.get('/courses/available').data
    assert b'SQL Lab' not in student.get('/assignments/').data


def test_request_again_after_decline(setup):
    app, admin, student = setup
    submit(student, '/courses/1/request')
    submit(admin, '/courses/1/decline/2')
    assert b'Request again' in student.get('/courses/available').data
    assert submit(student, '/courses/1/request').status_code == 302
    assert submit(student, '/courses/1/request').status_code == 409
    assert b'Pending approval' in student.get('/courses/available').data
    assert b'SQL Lab' not in student.get('/assignments/').data
    assert submit(admin, '/courses/1/approve/2').status_code == 302
    assert b'SQL Lab' in student.get('/assignments/').data


def test_cancel_pending_request(setup):
    app, admin, student = setup
    submit(student, '/courses/1/request')
    assert b'Cancel request' in student.get('/courses/available').data
    assert submit(admin, '/courses/1/cancel').status_code == 403
    assert student.post('/courses/1/cancel').status_code == 400
    assert submit(student, '/courses/1/cancel').status_code == 302
    assert submit(admin, '/courses/1/approve/2').status_code == 404
    assert b'Request enrollment' in student.get('/courses/available').data
    assert submit(student, '/courses/1/request').status_code == 302
    submit(admin, '/courses/1/decline/2')
    assert submit(student, '/courses/1/cancel').status_code == 404


def test_roster_only_includes_approved_students(setup):
    app, admin, student = setup
    path = '/courses/1/students'
    assert b'View enrolled students' in admin.get('/courses/').data
    assert student.get(path).status_code == 403
    submit(student, '/courses/1/request')
    assert b'No enrolled students' in admin.get(path).data
    submit(admin, '/courses/1/approve/2')
    assert b'sam@example.org' in admin.get(path).data
    assert b'View enrolled students' not in student.get('/courses/').data


def test_removal_revokes_access_until_reapproved(setup):
    app, admin, student = setup
    submit(student, '/courses/1/request')
    submit(admin, '/courses/1/approve/2')
    submit(student, '/assignments/1/toggle')
    path = '/courses/1/remove/2'
    assert submit(student, path).status_code == 403
    assert admin.post(path).status_code == 400
    assert submit(admin, path).status_code == 302
    assert submit(admin, path).status_code == 404
    assert b'Databases' not in student.get('/courses/').data
    assert b'SQL Lab' not in student.get('/assignments/').data
    assert submit(student, '/assignments/1/toggle').status_code == 404
    submit(student, '/courses/1/request')
    assert b'SQL Lab' not in student.get('/assignments/').data
    submit(admin, '/courses/1/approve/2')
    assert b'Completed' in student.get('/assignments/').data


def test_drop_own_enrollment_only(setup):
    app, admin, student = setup
    with app.app_context():
        with get_db() as db:
            db.execute("INSERT INTO users VALUES(3,'Peer','peer@example.org','hash','student')")
            db.execute("INSERT INTO enrollments VALUES(3,1)")
            db.execute("INSERT INTO courses VALUES(2,2,'Legacy','OLD')")
            db.execute("INSERT INTO enrollments VALUES(2,2)")
    submit(student, '/courses/1/request')
    submit(admin, '/courses/1/approve/2')
    assert student.get('/courses/').data.count(b'Drop course') == 1
    assert submit(student, '/courses/2/drop').status_code == 404
    path = '/courses/1/drop'
    assert submit(admin, path).status_code == 403
    assert student.post(path).status_code == 400
    assert submit(student, path, student_id='3').status_code == 302
    assert submit(student, path).status_code == 404
    assert b'SQL Lab' not in student.get('/assignments/').data
    roster = admin.get('/courses/1/students').data
    assert b'peer@example.org' in roster and b'sam@example.org' not in roster
    assert submit(student, '/courses/1/request').status_code == 302


def test_other_admin_cannot_manage_requests_or_roster(setup):
    app, admin, student = setup
    with app.app_context():
        with get_db() as db:
            db.execute("INSERT INTO users VALUES(3,'Other','other@example.org','hash','admin')")
    other = app.test_client()
    with other.session_transaction() as session:
        session['user_id'] = 3
    submit(student, '/courses/1/request')
    assert submit(other, '/courses/1/decline/2').status_code == 404
    assert submit(admin, '/courses/1/approve/2').status_code == 302
    assert other.get('/courses/1/students').status_code == 404
    assert submit(other, '/courses/1/remove/2').status_code == 404
    assert b'SQL Lab' in student.get('/assignments/').data
