# Phase 1 implementation plan

Scope: student accounts, personal courses, and assignments with due dates and completion status. Python/Flask, server-rendered HTML/CSS, SQLite via sqlite3, Flask-WTF for CSRF protection, pytest and GitHub Actions. No GPA calculator, exam calendar or deployment in this starter. Confirm the division with the team. All features are planned, not implemented.

## Shared rules
- Use parameterized SQL (`?` placeholders) with `db.get_db()`; commit after changes.
- Use `session['user_id']` for the signed-in user's ID. Require login on all private routes. Never trust a user ID passed by a form.
- Every course query must be scoped by `user_id`. Every assignment query must join courses and check the owner's ID, including writes.
- Use POST for changes, include `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">` in all POST forms, and redirect after successful writes.
- Validate required fields; validate date with `date.fromisoformat`; accept only Pending/Completed statuses. Handle duplicate email/course codes. Deleting a course deletes its assignments; explicitly warn the user before confirming deletion.
- Do not commit credentials, the database, virtual environments or real student data. The development secret is random per run, so sessions reset on restart. Set a persistent environment SECRET_KEY before deployment.
- Each member implements, tests and commits their own work. Review each PR before merging; use a separate fix branch for actual discovered bugs.

## Proposed feature owners and interfaces

### Abdelrahman Hesham — Authentication
Branch: `feature/authentication`. Create `auth.py` with Blueprint `auth` and routes `/register`, `/login`, `/logout` (POST). Use Werkzeug `generate_password_hash` and `check_password_hash`, clear session on login/logout, and set `session['user_id']` on login. Create forms, add navigation, and implement a `login_required` decorator in `auth.py` for private routes (check user_id and existence of user). Register blueprint in `create_app`. Test valid registration, duplicate email, invalid login, logout and blocked anonymous access. Coordinate the auth interface with teammates.

### Ahmed Hatem — Course management
Branch: `feature/course-management`. Create `courses.py`, Blueprint `courses`, and routes `/courses` (GET), `/courses/add` (GET/POST), `/courses/<int:id>/edit` (GET/POST), `/courses/<int:id>/delete` (POST). Use the shared auth decorator; query only the current user's courses. Add templates and tests for CRUD, empty names, duplicate course codes and forbidden access by another account. Register blueprint and add navigation.

### Yousef Khattab — Assignment management
Branch: `feature/assignment-management`. Create `assignments.py`, Blueprint `assignments`, and routes `/assignments` (GET), `/assignments/add` (GET/POST), `/assignments/<int:id>/edit` (GET/POST), `/assignments/<int:id>/delete` (POST). Show only the current user's courses in forms. Check ownership on the server before reads and writes. Validate dates and status. Add templates, navigation and tests for CRUD and access control. Register blueprint. If time allows, show course and assignment counts on the home page for logged-in students.

## Running locally (Windows PowerShell)
From the repository root: `python -m venv .venv`, then `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.\.venv\Scripts\python.exe app.py`. Open http://127.0.0.1:5000. Run tests with `.\.venv\Scripts\python.exe -m pytest -q`.

## Demo acceptance
Create a student account, log in, add a course, add an assignment, mark it completed, log out and log in again. Verify data persists and a second account cannot access the first account's data. Inspect the actual PRs, reviews, contributions and CI result. Starter tests alone do not establish that these features work.
