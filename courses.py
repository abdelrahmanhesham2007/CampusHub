import sqlite3
from flask import Blueprint, g, render_template, request, redirect, url_for, flash
from auth import admin_required, login_required
from db import get_db

bp = Blueprint("courses", __name__, url_prefix="/courses")


@bp.get("/")
@login_required
def index():
    if g.user['role'] == 'admin':
        query = "SELECT * FROM courses WHERE user_id = ? ORDER BY code"
    else:
        query = ("SELECT c.* FROM courses c JOIN enrollments e ON e.course_id = c.id "
                 "WHERE e.student_id = ? ORDER BY c.code")
    courses = get_db().execute(query, (g.user['id'],)).fetchall()
    return render_template("courses.html", courses=courses)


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
@login_required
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
@login_required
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
