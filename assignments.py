from datetime import date, datetime
from zoneinfo import ZoneInfo
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from auth import admin_required, login_required
from db import get_db

bp = Blueprint('assignments', __name__, url_prefix='/assignments')


def cairo_today():
    return datetime.now(ZoneInfo('Africa/Cairo')).date().isoformat()


def get_user_courses():
    return get_db().execute(
        'SELECT id, name, code FROM courses WHERE user_id = ? ORDER BY code',
        (g.user['id'],)
    ).fetchall()


def get_assignment(assignment_id):
    # Admin editing is scoped to courses they manage.
    assignment = get_db().execute(
        'SELECT a.id, a.course_id, a.title, a.due_date, c.name AS course_name, c.code AS course_code '
        'FROM assignments a JOIN courses c ON c.id = a.course_id '
        'WHERE a.id = ? AND c.user_id = ?',
        (assignment_id, g.user['id'])
    ).fetchone()
    if assignment is None:
        abort(404)
    return assignment


def read_form(courses):
    title = request.form.get('title', '').strip()
    course_id = request.form.get('course_id', '')
    due_date = request.form.get('due_date', '').strip()
    errors = []

    if not title or len(title) > 200:
        errors.append('Title is required (max 200 characters).')

    if course_id not in {str(c['id']) for c in courses}:
        errors.append('Choose one of your courses.')

    try:
        due_date = date.fromisoformat(due_date).isoformat()
    except ValueError:
        errors.append('Enter a valid due date.')

    data = {
        'title': title,
        'course_id': course_id,
        'due_date': due_date
    }

    return data, errors


@bp.get('/')
@login_required
def index():
    if g.user['role'] == 'admin':
        query = """
            SELECT a.id, a.title, a.due_date, c.name AS course_name, c.code AS course_code
            FROM assignments a JOIN courses c ON c.id = a.course_id
            WHERE c.user_id = ? ORDER BY a.due_date, a.id
        """
    else:
        query = """
            SELECT a.id, a.title, a.due_date, c.name AS course_name, c.code AS course_code,
                   CASE WHEN done.assignment_id IS NULL THEN 'Pending' ELSE 'Completed' END AS status
            FROM assignments a JOIN courses c ON c.id = a.course_id
            JOIN enrollments e ON e.course_id = c.id
            LEFT JOIN completions done ON done.assignment_id = a.id AND done.student_id = e.student_id
            WHERE e.student_id = ? ORDER BY done.assignment_id IS NOT NULL, a.due_date, a.id
        """
    assignments = get_db().execute(query, (g.user['id'],)).fetchall()

    status = request.args.get('status')
    if g.user['role'] != 'student' or status not in ('Pending', 'Completed'):
        status = 'All'
    if status != 'All':
        assignments = [a for a in assignments if a['status'] == status]

    return render_template('assignments/index.html', assignments=assignments,
                           status=status, today=cairo_today())


@bp.get('/overdue')
@login_required
def overdue():
    if g.user['role'] != 'student':
        abort(403)
    assignments = get_db().execute(
        """
        SELECT a.id, a.title, a.due_date, c.name AS course_name, c.code AS course_code
        FROM assignments a JOIN courses c ON c.id = a.course_id
        JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN completions done ON done.assignment_id = a.id AND done.student_id = e.student_id
        WHERE e.student_id = ? AND done.assignment_id IS NULL AND a.due_date < ?
        ORDER BY a.due_date, a.id
        """,
        (g.user['id'], cairo_today())
    ).fetchall()
    return render_template('assignments/overdue.html', assignments=assignments)


@bp.route('/new', methods=['GET', 'POST'])
@admin_required
def create():
    courses = get_user_courses()
    form = {'title': '', 'course_id': '', 'due_date': ''}
    if request.method == 'POST':
        form, errors = read_form(courses)
        if errors:
            for error in errors:
                flash(error)
        else:
            conn = get_db()
            conn.execute(
                'INSERT INTO assignments(course_id, title, due_date) VALUES (?, ?, ?)',
                (int(form['course_id']), form['title'], form['due_date'])
            )
            conn.commit()
            flash('Assignment added.')
            return redirect(url_for('assignments.index'))
    return render_template('assignments/form.html', form=form, courses=courses,
                           heading='Add assignment')


@bp.route('/<int:assignment_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit(assignment_id):
    assignment = get_assignment(assignment_id)
    courses = get_user_courses()
    form = {'title': assignment['title'], 'course_id': str(assignment['course_id']),
            'due_date': assignment['due_date']}
    if request.method == 'POST':
        form, errors = read_form(courses)
        if errors:
            for error in errors:
                flash(error)
        else:
            conn = get_db()
            conn.execute(
                'UPDATE assignments SET course_id = ?, title = ?, due_date = ? WHERE id = ?',
                (int(form['course_id']), form['title'], form['due_date'], assignment_id)
            )
            if int(form['course_id']) != assignment['course_id']:
                conn.execute('DELETE FROM completions WHERE assignment_id = ?', (assignment_id,))
            conn.commit()
            flash('Assignment updated.')
            return redirect(url_for('assignments.index'))
    return render_template('assignments/form.html', form=form, courses=courses,
                           heading='Edit assignment')


@bp.post('/<int:assignment_id>/toggle')
@login_required
def toggle(assignment_id):
    if g.user['role'] != 'student':
        abort(403)
    key = (g.user['id'], assignment_id)
    with get_db() as db:
        db.execute('BEGIN IMMEDIATE')
        enrolled = db.execute(
            'SELECT 1 FROM enrollments e JOIN assignments a ON a.course_id = e.course_id '
            'WHERE e.student_id = ? AND a.id = ?', key
        ).fetchone()
        if not enrolled:
            abort(404)
        removed = db.execute(
            'DELETE FROM completions WHERE student_id = ? AND assignment_id = ?', key
        ).rowcount
        if not removed:
            db.execute('INSERT INTO completions(student_id, assignment_id) VALUES (?, ?)', key)
    flash('Marked as Pending.' if removed else 'Marked as Completed.')
    return redirect(url_for('assignments.index'))


@bp.post('/<int:assignment_id>/delete')
@admin_required
def delete(assignment_id):
    get_assignment(assignment_id)
    conn = get_db()
    conn.execute('DELETE FROM assignments WHERE id = ?', (assignment_id,))
    conn.commit()
    flash('Assignment deleted.')
    return redirect(url_for('assignments.index'))