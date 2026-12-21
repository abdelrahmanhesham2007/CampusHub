# CampusHub system models

These models describe the Phase 2 target. [Requirements](../SRS.md) identify the features under review. Actors are roles. Operations in the class diagram map to Flask blueprint functions and SQLite operations.

## 1 · Use cases

![Students, administrators and operator connected to CampusHub use cases](use-cases.svg)

The student and administrator share account services. Membership decisions and catalog maintenance belong to the managing administrator. Provisioning is local to the operator.

## 2 · System context

```mermaid
flowchart TD
  Student[Student browser] -->|requests and progress| Hub[CampusHub]
  Admin[Administrator browser] -->|course and membership decisions| Hub
  Hub -->|enrolled work| Student
  Hub -->|requests and rosters| Admin
  Operator[Operator] -->|provision administrator| Hub
  Actions[GitHub Actions] -->|publish tested revision| Hub
```

## 3 · Class model

```mermaid
classDiagram
  class User {
    +int id
    +string name
    +string email
    -string password_hash
    +string role
    +editName()
    +changePassword()
  }
  class Course {
    +int id
    +string name
    +string code
    +edit()
    +listStudents()
  }
  class Assignment {
    +int id
    +string title
    +date due_date
    +isOverdue()
  }
  class EnrollmentRequest {
    +string status
    +approve()
    +decline()
    +cancel()
  }
  class Enrollment {
    +drop()
    +remove()
  }
  class Completion {
    +toggle()
  }
  User "1" --> "0..*" Course : owns
  Course "1" *-- "0..*" Assignment : contains
  User "1" -- "0..*" EnrollmentRequest : submits
  Course "1" -- "0..*" EnrollmentRequest : receives
  User "1" -- "0..*" Enrollment : holds
  Course "1" -- "0..*" Enrollment : admits
  User "1" -- "0..*" Completion : records
  Assignment "1" -- "0..*" Completion : tracks
```

A student is a User with the student role. New managed courses belong to administrators. Legacy private records retain the original owner.

## 4 · Sequence — registration

```mermaid
sequenceDiagram
  actor V as Visitor
  participant A as Flask auth
  participant D as SQLite
  V->>A: Submit registration and CSRF token
  alt Invalid fields
    A-->>V: Display validation error
  else Valid fields
    A->>D: Insert student with password hash
    alt Duplicate address
      D-->>A: Integrity error
      A->>D: Roll back
      A-->>V: Show duplicate warning
    else Insert succeeds
      A->>D: Commit record
      A->>A: Clear session and set new user ID
      A-->>V: Redirect to signed-in home
    end
  end
```

## 5 · Sequence — course approval

```mermaid
sequenceDiagram
  actor S as Student
  participant C as Courses
  participant D as SQLite
  actor A as Course admin
  S->>C: Request enrollment
  C->>D: Insert pending request or reopen declined request
  C-->>S: Pending approval
  A->>C: List requests
  C->>D: Read pending requests for owned courses
  C-->>A: Applicants
  alt Approve
    A->>C: Approve student
    C->>D: Delete owned pending request and insert enrollment atomically
    C-->>A: Approved
    S->>C: Refresh My Courses
    C-->>S: Enrolled course
  else Decline
    A->>C: Decline student
    C->>D: Update pending request after ownership check
    C-->>A: Declined
  end
```

## 6 · Sequence — assignment completion

```mermaid
sequenceDiagram
  actor S as Student
  participant A as Assignments
  participant D as SQLite
  S->>A: POST toggle with CSRF token
  A->>D: Check enrollment for session user and assignment
  alt Not enrolled
    A-->>S: 404
  else Enrolled
    A->>D: Delete personal completion if present
    opt No row removed
      A->>D: Insert personal completion
    end
    A->>D: Commit
    A-->>S: Redirect to updated assignments
  end
```

## 7 · Activity — choosing a course

```mermaid
flowchart TD
  Start([Browse catalog]) --> Pick[Select course]
  Pick --> Request[Request enrollment]
  Request --> Pending{Next action}
  Pending -->|Student cancels| End1([Available again])
  Pending -->|Admin declines| Retry{Request again?}
  Retry -->|Yes| Request
  Retry -->|No| End2([Declined])
  Pending -->|Admin approves| Enroll[Create enrollment]
  Enroll --> View([View assignments])
```

## 8 · State machine — student membership in one course

```mermaid
stateDiagram-v2
  [*] --> Available
  Available --> Pending: request
  Pending --> Available: cancel
  Pending --> Declined: decline
  Declined --> Pending: request again
  Pending --> Enrolled: approve
  Enrolled --> Available: drop or remove
```

Available means neither an enrollment nor a request exists. Enrolled is represented by an enrollment row. Only pending and declined are stored in the request table.

## 9 · Architecture and delivery

```mermaid
flowchart TD
  Browser[Student or admin browser] -->|HTTPS| WSGI[PythonAnywhere WSGI]
  WSGI --> App[Flask application factory]
  App --> Auth[Authentication and role guards]
  App --> Courses[Courses blueprint]
  App --> Tasks[Assignments blueprint]
  Courses --> Auth
  Tasks --> Auth
  Auth --> DB[SQLite access in db.py]
  Courses --> DB
  Tasks --> DB
  DB --> File[(Persistent SQLite file)]
  App --> HTML[Jinja templates and CSS]
  HTML --> Browser
  Git[GitHub main] --> Tests[Actions pytest job]
  Tests -->|success and configured host| Deploy[Upload release and reload]
  Deploy --> WSGI
```

The hosting path is the deployment target. A successful test job alone does not verify a live deployment.

## 10 · Entity relationships

```mermaid
erDiagram
  USERS ||--o{ COURSES : owns
  COURSES ||--o{ ASSIGNMENTS : contains
  USERS ||--o{ ENROLLMENTS : joins
  COURSES ||--o{ ENROLLMENTS : includes
  USERS ||--o{ ENROLLMENT_REQUESTS : requests
  COURSES ||--o{ ENROLLMENT_REQUESTS : receives
  USERS ||--o{ COMPLETIONS : marks
  ASSIGNMENTS ||--o{ COMPLETIONS : has
  USERS {
    int id PK
    text name
    text email UK
    text password_hash
    text role
  }
  COURSES {
    int id PK
    int user_id FK
    text name
    text code
  }
  ASSIGNMENTS {
    int id PK
    int course_id FK
    text title
    text due_date
    text status "legacy"
  }
  ENROLLMENTS {
    int student_id PK,FK
    int course_id PK,FK
  }
  ENROLLMENT_REQUESTS {
    int student_id PK,FK
    int course_id PK,FK
    text status
  }
  COMPLETIONS {
    int student_id PK,FK
    int assignment_id PK,FK
  }
```

Paired keys prevent duplicate memberships, requests and completions. SQLite triggers guard new codes across owners while retaining older duplicates.
