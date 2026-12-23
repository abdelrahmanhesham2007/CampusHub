# CampusHub

A student academic management system developed for the
CSCI313 Software Engineering course at Nile University.

## Phase 2 Release

[Requirements](docs/SRS.md) · [System models](docs/diagrams/README.md) · [Test plan](docs/Test-Plan.md) · [Backlog](docs/Product-Backlog.md) · [Milestones](docs/Milestones.md) · [Scrum](docs/Scrum.md)

## Live Demo

https://campushubnu.pythonanywhere.com/

## Phase 2 Features

- Edit Profile Name
- Change Password
- Course Search
- Course Sorting
- Assignment Status Filtering
- Overdue Assignments

## Project Status

- Application deployed successfully.
- All six Phase 2 features implemented and merged.
- 55 automated tests passed on revision 66c0394.
- Automated testing and deployment configured using GitHub Actions.
## Project Overview

CampusHub helps university students organize their courses,
manage assignments, and track academic deadlines.

## Team Members

| Member | Responsibility |
|---|---|
| Abdelrahman Hesham | Project Setup, Authentication and Bug Fixes |
| Ahmed Hatem | Course Management |
| Yousef Khattab | Assignment Management |

## Implemented Features

### Authentication
- Successful registration signs the student in and opens their home page.
- Invalid or duplicate registrations leave the visitor signed out.
- Login and logout.
- Password hashing.
- Session management.

### Course Management
- Admins add courses on a separate page and manage their own courses. Students have read-only access to enrolled courses.
- New course codes must be unique across all owners, including private legacy courses. Adding or editing a course ignores case and surrounding spaces. Existing duplicates are preserved until renamed.
- Course ownership protection.

### Assignment Management
- Admins manage assignments for their courses. Students see only enrolled assignments.
- Associate assignments with courses.
- Track deadlines.
- Students toggle their own completion. Moving an assignment to another course clears its previous completions.

## Technology Stack

- Python
- Flask
- HTML and CSS
- SQLite
- Flask-WTF
- Pytest
- Git and GitHub
- GitHub Actions

## Installation

Clone the repository:

```bash
git clone https://github.com/abdelrahmanhesham2007/CampusHub.git
cd CampusHub
```

### Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000

### macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app app:create_app run --host localhost --port 5001
```

Open http://localhost:5001

## Automated Testing

Windows:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

macOS:

```bash
.venv/bin/python -m pytest -v
```

Phase 1 baseline test results:

| Module | Passed Tests |
|---|---:|
| Base Application | 2 |
| Authentication | 4 |
| Course Management | 10 |
| Assignment Management | 10 |
| Bug Fix Regression | 2 |
| Roles and migration | 3 |
| Enrollment | 10 |
| Total | 41 |

The baseline passed all 41 tests. See the test plan for Phase 2 integration results.

## GitHub Workflow

- GitHub Issues for task management.
- GitHub Projects for progress tracking.
- Dedicated feature and bugfix branches.
- Meaningful individual commits.
- Pull requests and peer code reviews.
- Automated testing through GitHub Actions.

## Project Links

- [Project Board](https://github.com/users/abdelrahmanhesham2007/projects/1/views/1)
- [Issues](https://github.com/abdelrahmanhesham2007/CampusHub/issues)
- [Pull Requests](https://github.com/abdelrahmanhesham2007/CampusHub/pulls)
- [GitHub Actions](https://github.com/abdelrahmanhesham2007/CampusHub/actions)

## Project Status

Phase 1 core functionality is implemented and locally tested.
Live deployment and additional features are reserved for Phase 2.

## Local administrator setup

Stop the app and back up instance/campushub.sqlite3 before upgrading.
The first startup keeps existing accounts as students, enrolls each in their
original courses and copies completed work once. Registration always creates a student.

From the activated virtual environment run `python -m flask --app app auth create-admin admin@example.org`.
Use a fresh address and enter the password twice at the hidden prompts.
Sign in normally with that address. Existing accounts cannot be promoted by this command.

## Enrollment demo

1. As an administrator open Courses → Add Course. Save the name and code. Open Assignments → Add assignment and select the course.
2. In a private browser window register a student. Open Courses → Browse courses → Request enrollment.
3. Check Pending approval. The course and its assignments stay off the student's own lists.
4. In the administrator window open Courses → Enrollment requests. Check the student's email and select Approve.
5. Refresh the student's My Courses and Assignments. Mark the assignment completed.
6. Enroll a second student to verify their copy is still pending.

Each administrator manages only courses they created. A request grants no access
until the course owner approves it. Student-created Phase 1 records remain
private and read-only. The legacy assignments.status column is retained for
upgrade compatibility. Current progress comes from completions.

### Request decisions

Students can cancel a pending request under Browse courses. The course admin can
approve or decline it under Enrollment requests. Declined students see the decision
and can select Request again. Only approval unlocks assignments.

### Course roster and withdrawal

From My Courses the managing admin can select View enrolled students to see
approved students and remove one. A student can select Drop course on their
own course. Both actions require confirmation and immediately revoke access
to the course and its assignments. They preserve the student's completion
history. Rejoining requires a new request and approval. Private Phase 1
courses cannot be dropped because they are unavailable for re-enrollment.

To verify, enroll two test students, then mark one student's assignment
complete. Remove that student and verify the second student still has
access. Have the removed student request approval again. Once approved,
check that the completed assignment is still marked complete.
