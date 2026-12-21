CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK(length(trim(name)) > 0),
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('student', 'admin'))
);
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL CHECK(length(trim(name)) > 0),
    code TEXT NOT NULL COLLATE NOCASE CHECK(length(trim(code)) > 0),
    UNIQUE(user_id, code)
);
CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK(length(trim(title)) > 0),
    due_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Completed'))
);

CREATE TABLE IF NOT EXISTS enrollments (
    student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    PRIMARY KEY(student_id, course_id)
);
CREATE TABLE IF NOT EXISTS completions (
    student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assignment_id INTEGER NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
    PRIMARY KEY(student_id, assignment_id)
);

CREATE TABLE IF NOT EXISTS enrollment_requests (
    student_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'declined')),
    PRIMARY KEY(student_id, course_id)
);

-- Old databases may already contain duplicates across owners. Keep those
-- records intact while enforcing uniqueness on all new codes.
CREATE INDEX IF NOT EXISTS courses_code_lookup ON courses(trim(code) COLLATE NOCASE);

CREATE TRIGGER IF NOT EXISTS courses_unique_code_insert
BEFORE INSERT ON courses
WHEN EXISTS (
    SELECT 1 FROM courses WHERE trim(code) COLLATE NOCASE = trim(NEW.code)
)
BEGIN
    SELECT RAISE(ABORT, 'Course code already exists.');
END;

CREATE TRIGGER IF NOT EXISTS courses_unique_code_update
BEFORE UPDATE OF code ON courses
WHEN trim(NEW.code) COLLATE NOCASE <> trim(OLD.code)
AND EXISTS (
    SELECT 1 FROM courses WHERE trim(code) COLLATE NOCASE = trim(NEW.code)
    AND id <> OLD.id
)
BEGIN
    SELECT RAISE(ABORT, 'Course code already exists.');
END;
