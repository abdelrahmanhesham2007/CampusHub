import re
import pytest
from app import create_app
from db import get_db
from werkzeug.security import check_password_hash


@pytest.fixture
def app(tmp_path):
    return create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'auth.sqlite3'), 'SECRET_KEY': 'test-only'})


def post(client, path, data):
    page = client.get(path if path != '/logout' else '/')
    token = re.search(r'name="csrf_token" value="([^"]+)"', page.get_data(as_text=True)).group(1)
    return client.post(path, data={**data, 'csrf_token': token})


def register(client):
    return post(client, '/register', {'name': 'Demo Student', 'email': 'student@example.com', 'password': 'password123'})


def test_registration_opens_the_new_account(app):
    client = app.test_client()
    register(client)
    post(client, '/logout', {})
    response = post(client, '/register', {
        'name': 'Second Student', 'email': 'second@example.com', 'password': 'password123',
    })
    assert response.status_code == 302
    assert response.location == '/'
    assert b'Welcome, Second Student!' in client.get('/').data


def test_register_and_duplicate(app):
    client = app.test_client()
    assert register(client).status_code == 302
    with app.app_context():
        user = get_db().execute('SELECT * FROM users').fetchone()
        assert user['password_hash'] != 'password123'
        assert check_password_hash(user['password_hash'], 'password123')
    assert post(client, '/logout', {}).status_code == 302
    assert b'already exists' in register(client).data
    with client.session_transaction() as session:
        assert 'user_id' not in session


def test_login_and_logout(app):
    client = app.test_client()
    register(client)
    assert post(client, '/logout', {}).status_code == 302
    assert b'Invalid email or password' in post(client, '/login', {'email': 'student@example.com', 'password': 'wrong'}).data
    assert post(client, '/login', {'email': 'student@example.com', 'password': 'password123'}).status_code == 302
    with client.session_transaction() as session:
        assert session['user_id'] == 1
    assert b'Welcome, Demo Student!' in client.get('/').data
    assert post(client, '/logout', {}).status_code == 302
    with client.session_transaction() as session:
        assert 'user_id' not in session


def test_validation_and_csrf(app):
    client = app.test_client()
    assert client.post('/register', data={}).status_code == 400
    response = post(client, '/register', {'name': '', 'email': 'bad', 'password': 'short'})
    assert b'Enter a valid' in response.data
    with client.session_transaction() as session:
        assert 'user_id' not in session
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0


def test_profile_is_scoped_to_current_user(app):
    client = app.test_client()
    assert client.get('/profile').location == '/login'
    register(client)
    with app.app_context():
        with get_db() as db:
            db.execute("INSERT INTO users VALUES(2,'Other','other@example.org','hash','student')")
    assert client.post('/profile', data={'name': 'x'}).status_code == 400
    assert post(client, '/profile', dict(name='  New Name  ', user_id=2, role='admin')).status_code == 302
    assert b'New Name (student)' in client.get('/').data
    with app.app_context():
        assert get_db().execute('SELECT name FROM users WHERE id=2').fetchone()[0] == 'Other'


def test_profile_name_boundaries(app):
    client = app.test_client()
    register(client)
    for value in ('  ', 'x' * 101):
        assert b'1 to 100' in post(client, '/profile', dict(name=value)).data
    assert b'Demo Student' in client.get('/').data
    assert post(client, '/profile', dict(name='x' * 100)).status_code == 302


def test_password_change_requires_reauthentication(app):
    c = app.test_client()
    path = '/change-password'
    assert c.get(path).location == '/login'
    register(c)
    data = dict(current='password123', new='new-password', confirm='new-password')
    assert c.post(path, data=data).status_code == 400
    assert post(c, path, data).location == '/login'
    assert c.get('/profile').location == '/login'
    login = dict(email='student@example.com', password='password123')
    assert b'Invalid email' in post(c, '/login', login).data
    assert post(c, '/login', dict(login, password=data['new'])).location == '/'


def test_rejected_password_changes_leave_credentials_intact(app):
    c = app.test_client()
    register(c)
    data = dict(current='password123', new='new-password', confirm='new-password')
    for change in (dict(current='wrong'), dict(confirm='other'), dict(new='short'),
                   dict(new='x' * 129), dict(new='password123', confirm='password123')):
        assert post(c, '/change-password', dict(data, **change)).status_code == 200
    with app.app_context():
        assert check_password_hash(get_db().execute('SELECT password_hash FROM users').fetchone()[0],
                                   'password123')
