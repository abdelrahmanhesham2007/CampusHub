# CampusHub - Phase 1 Documentation

## 1. Project Scope

CampusHub is a web-based academic management system
that allows students to manage personal courses,
assignments and deadlines.

## 2. Technical Decisions

- Python as the programming language.
- Flask as a lightweight web framework.
- SQLite for simple local database management.
- HTML and CSS for the user interface.
- Flask-WTF for CSRF protection.
- Pytest for automated testing.
- GitHub Actions for continuous integration.

These technologies were selected to keep the
application simple and maintainable.

## 3. System Architecture

The application uses a modular architecture.

- app.py: Application initialization.
- auth.py: Authentication and session management.
- courses.py: Course management.
- assignments.py: Assignment management.
- db.py: Database connection and initialization.
- schema.sql: Database structure.
- templates/: HTML user interfaces.
- static/: CSS styling.
- tests/: Automated tests.

## 4. Database Design

The database contains three main tables:

- users
- courses
- assignments

A user can own multiple courses.
A course can contain multiple assignments.

## 5. Team Responsibilities

- Abdelrahman Hesham: Project setup, authentication
  and assignment validation bug fix.
- Ahmed Hatem: Course management.
- Yousef Khattab: Assignment management.

## 6. Branching Strategy

- main
- feature/project-setup
- feature/authentication
- feature/course-management
- feature/assignment-management
- bugfix/assignment-validation

Changes are integrated through pull requests
and peer code reviews.

## 7. Testing

The latest recorded local test run passed all
22 automated tests.

Testing covers CRUD operations, authentication,
input validation, ownership protection, database
constraints and regression cases.

## 8. Bug Fix

Malformed assignment course IDs could cause
an invalid integer conversion.

The validation was updated to compare submitted
IDs directly against the student's available courses.

Two regression test cases were added.

Related Issue: #8
Related Pull Request: #9

## 9. Continuous Integration

GitHub Actions automatically installs dependencies
and runs pytest on push and pull request events.

## 10. Phase 1 Status

Core functionality is implemented and locally tested.
Final documentation and submission review remain
part of the Phase 1 completion process.

## 11. Future Work

Additional features, comprehensive testing,
UML diagrams, SRS documentation and live deployment
will be addressed in Phase 2.