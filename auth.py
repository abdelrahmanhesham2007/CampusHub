from functools import wraps
import sqlite3
import click
from flask import abort, Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_db

bp = Blueprint('auth', __name__)


@bp.before_app_request
def load_user():
    user_id = session.get('user_id')
    g.user = None if user_id is None else get_db().execute(
        'SELECT id, name, email, role FROM users WHERE id = ?', (user_id,)
    ).fetchone()
    if user_id is not None and g.user is None:
        session.clear()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for('auth.login'))
        return view(*args, **kwargs)
    return wrapped


def start_session(user_id):
    session.clear()
    session['user_id'] = user_id


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if g.user is not None:
        return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not name or len(name) > 100 or '@' not in email or not all(email.split('@', 1)) or email.count('@') != 1 or any(c.isspace() for c in email) or len(email) > 254 or not 8 <= len(password) <= 128:
            flash('Enter a valid name, email and password (8–128 characters).')
        else:
            conn = get_db()
            try:
                cursor = conn.execute(
                    'INSERT INTO users(name, email, password_hash) VALUES (?, ?, ?)',
                    (name, email, generate_password_hash(password)),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                conn.rollback()
                flash('An account with this email already exists.')
            else:
                start_session(cursor.lastrowid)
                return redirect(url_for('home'))
    return render_template('register.html')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.user is not None:
        return redirect(url_for('home'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = get_db().execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        if user is not None and len(password) <= 128 and check_password_hash(user['password_hash'], password):
            start_session(user['id'])
            return redirect(url_for('home'))
        flash('Invalid email or password.')
    return render_template('login.html')


@bp.post('/logout')
@login_required
def logout():
    session.clear()
    return redirect(url_for('home'))


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user['role'] != 'admin':
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@bp.cli.command('create-admin')
@click.argument('email')
@click.password_option()
def create_admin(email, password):
    """Create a new administrator locally without elevating a public account."""
    email = email.strip().lower()
    if (email.count('@') != 1 or not all(email.split('@')) or len(email) > 254
            or any(c.isspace() for c in email) or not 8 <= len(password) <= 128):
        raise click.ClickException('Enter a valid email and an 8–128 character password.')
    try:
        with get_db() as db:
            db.execute("INSERT INTO users(name, email, password_hash, role) "
                       "VALUES ('Admin', ?, ?, 'admin')", (email, generate_password_hash(password)))
    except sqlite3.IntegrityError:
        raise click.ClickException('Email already registered. Use a new address.')
    click.echo('Admin created.')


@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not 1 <= len(name) <= 100:
            flash('Enter a name of 1 to 100 characters.')
        else:
            with get_db() as db:
                db.execute('UPDATE users SET name = ? WHERE id = ?', (name, g.user['id']))
            flash('Display name updated.')
            return redirect(url_for('auth.profile'))
    return render_template('profile.html')


@bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current = request.form.get('current', '')
        new = request.form.get('new', '')
        user_id = g.user['id']
        db = get_db()
        previous = db.execute('SELECT password_hash FROM users WHERE id = ?', (user_id,)).fetchone()[0]
        if len(current) > 128 or not check_password_hash(previous, current):
            flash('Current password is incorrect.')
        elif not 8 <= len(new) <= 128 or new == current:
            flash('Choose a different password of 8 to 128 characters.')
        elif new != request.form.get('confirm'):
            flash('Passwords do not match.')
        else:
            with db:
                updated = db.execute(
                    'UPDATE users SET password_hash = ? WHERE id = ? AND password_hash = ?',
                    (generate_password_hash(new), user_id, previous))
            if updated.rowcount:
                session.clear()
                flash('Password changed. Please sign in again.')
                return redirect(url_for('auth.login'))
            flash('Password changed elsewhere. Try again.')
    return render_template('change_password.html')
