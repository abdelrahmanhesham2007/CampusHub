import sqlite3
from flask import abort, Blueprint, g, render_template, request, redirect, url_for, flash
from auth import admin_required, login_required
from db import get_db

bp = Blueprint("courses", __name__, url_prefix="/courses")


@bp.get("/")
@login_required
def index():
    if g.user['role'] == 'admin':
        query = "SELECT * FROM courses WHERE user_id = ? ORDER BY code"
    else:
        query = ("SELECT c.*, owner.role AS owner_role FROM courses c "
                 "JOIN users owner ON owner.id = c.user_id JOIN enrollments e ON e.course_id = c.id "
                 "WHERE e.student_id = ? ORDER BY c.code")
    courses = get_db().execute(query, (g.user['id'],)).fetchall()
    term = request.args.get("q", "").strip()
    if term:
        needle = term.casefold()
        courses = [c for c in courses if needle in c["name"].casefold()
                   or needle in c["code"].casefold()]
    order = request.args.get("sort", "code")
    if order in ("asc", "desc"):
        courses.sort(key=lambda c: c["name"].casefold(), reverse=order == "desc")
    else:
        order = "code"
    return render_template("courses.html", courses=courses, term=term, order=order)


@bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    if request.method == "GET":
        return render_template("add_course.html")
    name = request.form.get("name", "").strip()
    code = request.form.get("code", "").strip().upper()

    if not name or not code:
        flash("Please enter the course name and code.")
        return redirect(url_for("courses.index"))

    db = get_db()

    try:
        db.execute(
            "INSERT INTO courses (user_id, name, code) VALUES (?, ?, ?)",
            (g.user["id"], name, code)
        )
        db.commit()
        flash("Course added successfully.")

    except sqlite3.IntegrityError:
        db.rollback()
        flash("Course code already exists.")

    return redirect(url_for("courses.index"))


@bp.post("/<int:course_id>/edit")
@admin_required
def edit(course_id):
    name = request.form.get("name", "").strip()
    code = request.form.get("code", "").strip().upper()

    if not name or not code:
        flash("Please enter the course name and code.")
        return redirect(url_for("courses.index"))

    db = get_db()

    try:
        result = db.execute(
            "UPDATE courses SET name = ?, code = ? "
            "WHERE id = ? AND user_id = ?",
            (name, code, course_id, g.user["id"])
        )
        db.commit()

        if result.rowcount:
            flash("Course updated successfully.")
        else:
            flash("Course not found.")

    except sqlite3.IntegrityError:
        db.rollback()
        flash("Course code already exists.")

    return redirect(url_for("courses.index"))


@bp.post("/<int:course_id>/delete")
@admin_required
def delete(course_id):
    db = get_db()

    result = db.execute(
        "DELETE FROM courses WHERE id = ? AND user_id = ?",
        (course_id, g.user["id"])
    )

    db.commit()

    if result.rowcount:
        flash("Course deleted successfully.")
    else:
        flash("Course not found.")

    return redirect(url_for("courses.index"))


@bp.get("/available")
@login_required
def available():
    if g.user["role"] != "student":
        abort(403)
    courses = get_db().execute("""
        SELECT c.id, c.code, c.name, r.status
        FROM courses c JOIN users owner ON owner.id = c.user_id
        LEFT JOIN enrollment_requests r ON r.course_id = c.id AND r.student_id = ?
        WHERE owner.role = 'admin' AND NOT EXISTS (
            SELECT 1 FROM enrollments WHERE course_id = c.id AND student_id = ?
        ) ORDER BY c.code, c.name
    """, (g.user["id"], g.user["id"])).fetchall()
    return render_template("available.html", courses=courses)


@bp.post("/<int:course_id>/request")
@login_required
def request_enrollment(course_id):
    if g.user["role"] != "student":
        abort(403)
    student_id = g.user["id"]
    with get_db() as db:
        result = db.execute("""
            INSERT INTO enrollment_requests(student_id, course_id)
            SELECT ?, c.id FROM courses c JOIN users owner ON owner.id = c.user_id
            WHERE c.id = ? AND owner.role = 'admin' AND NOT EXISTS (
                SELECT 1 FROM enrollments WHERE student_id = ? AND course_id = c.id
            )
            ON CONFLICT(student_id, course_id) DO UPDATE SET status = 'pending'
            WHERE enrollment_requests.status = 'declined'
        """, (student_id, course_id, student_id))
        if not result.rowcount:
            abort(409)
    flash("Request sent. Waiting for admin approval.")
    return redirect(url_for("courses.available"))


@bp.get("/requests")
@admin_required
def requests():
    pending = get_db().execute("""
        SELECT r.course_id, r.student_id, c.code, c.name AS course_name, u.name, u.email
        FROM enrollment_requests r JOIN courses c ON c.id = r.course_id
        JOIN users u ON u.id = r.student_id
        WHERE c.user_id = ? AND r.status = 'pending' ORDER BY c.code, u.name
    """, (g.user["id"],)).fetchall()
    return render_template("requests.html", pending=pending)


@bp.post("/<int:course_id>/approve/<int:student_id>")
@admin_required
def approve(course_id, student_id):
    with get_db() as db:
        result = db.execute("""
            DELETE FROM enrollment_requests WHERE student_id = ? AND course_id = ?
            AND status = 'pending'
            AND course_id IN (SELECT id FROM courses WHERE user_id = ?)
        """, (student_id, course_id, g.user["id"]))
        if not result.rowcount:
            abort(404)
        db.execute("INSERT INTO enrollments(student_id, course_id) VALUES (?, ?)",
                   (student_id, course_id))
    flash("Enrollment approved.")
    return redirect(url_for("courses.requests"))


@bp.post("/<int:course_id>/decline/<int:student_id>")
@admin_required
def decline(course_id, student_id):
    with get_db() as db:
        changed = db.execute("""
            UPDATE enrollment_requests SET status = 'declined'
            WHERE student_id = ? AND course_id = ? AND status = 'pending'
            AND course_id IN (SELECT id FROM courses WHERE user_id = ?)
        """, (student_id, course_id, g.user["id"]))
        if not changed.rowcount:
            abort(404)
    flash("Enrollment declined.")
    return redirect(url_for("courses.requests"))


@bp.post("/<int:course_id>/cancel")
@login_required
def cancel_request(course_id):
    if g.user["role"] != "student":
        abort(403)
    with get_db() as db:
        result = db.execute("""
            DELETE FROM enrollment_requests
            WHERE student_id = ? AND course_id = ? AND status = 'pending'
        """, (g.user["id"], course_id))
        if not result.rowcount:
            abort(404)
    flash("Request cancelled.")
    return redirect(url_for("courses.available"))


@bp.get("/<int:course_id>/students")
@admin_required
def roster(course_id):
    db = get_db()
    course = db.execute("SELECT id, code, name FROM courses WHERE id = ? AND user_id = ?",
                        (course_id, g.user["id"])).fetchone()
    if not course:
        abort(404)
    students = db.execute("""
        SELECT u.id, u.name, u.email FROM users u
        JOIN enrollments e ON e.student_id = u.id
        WHERE e.course_id = ? ORDER BY u.name, u.email
    """, (course_id,)).fetchall()
    return render_template("roster.html", course=course, students=students)


@bp.post("/<int:course_id>/remove/<int:student_id>")
@admin_required
def remove_student(course_id, student_id):
    with get_db() as db:
        result = db.execute("""
            DELETE FROM enrollments WHERE course_id = ? AND student_id = ?
            AND course_id IN (SELECT id FROM courses WHERE user_id = ?)
        """, (course_id, student_id, g.user["id"]))
        if not result.rowcount:
            abort(404)
    flash("Student removed. Their assignment progress is saved.")
    return redirect(url_for("courses.roster", course_id=course_id))


@bp.post("/<int:course_id>/drop")
@login_required
def drop_course(course_id):
    if g.user["role"] != "student":
        abort(403)
    with get_db() as db:
        result = db.execute("""
            DELETE FROM enrollments WHERE course_id = ? AND student_id = ?
            AND course_id IN (SELECT c.id FROM courses c JOIN users u ON c.user_id = u.id
                              WHERE u.role = 'admin')
        """, (course_id, g.user["id"]))
        if not result.rowcount:
            abort(404)
    flash("Course dropped. Your progress is saved if you rejoin.")
    return redirect(url_for("courses.index"))
