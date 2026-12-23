# CampusHub · Software requirements specification

CSCI313 · Nile University · Phase 2 release specification · Version 1.0 · Updated 23 December 2026

## 1. Purpose and scope

CampusHub gives students a personal list of approved courses, deadlines and progress. A course administrator controls membership and publishes assignments. This document specifies the Phase 2 release scope. The [backlog](Product-Backlog.md) distinguishes baseline behavior from the six Phase 2 features implemented and merged into the project. Documented acceptance criteria remain subject to final manual verification where indicated. A completion records the student's own progress. It does not constitute a file submission, grade or instructor approval.

### Actors and boundaries

| Actor | Access |
|---|---|
| Visitor | Home, registration, sign-in |
| Student | Own profile, catalog, own requests, enrolled courses, personal assignment status |
| Administrator | Own profile and managed courses, their applicants, rosters and assignments |
| Operator | Trusted console for admin provisioning, deployment and backups |

An administrator manages only the courses they created. The public site does not expose an admin registration option. Email delivery, password recovery, grading, university single sign-on and Moodle synchronization are outside this release.

## 2. Interfaces and assumptions

A browser renders HTML and CSS from Flask and submits forms over HTTPS in production. Responses use redirects after successful writes and visible messages for validation errors. Dates are stored as ISO calendar dates. The overdue-deadline view uses Africa/Cairo. A single persistent SQLite database stores all users on a deployment. A local database and a deployed database are independent. No university account ownership verification is implied.

## 3. Functional requirements

Each row specifies an observable acceptance condition. P2 identifies the six Phase 2 features included in the release scope. Passing automated checks does not by itself establish every manual acceptance condition.

| ID | Trigger and required behavior | Verification |
|---|---|---|
| FR01 | Register with a trimmed name of 1–100 characters, a unique case-insensitive email with one @, nonempty parts, no whitespace and at most 254 characters, and an 8–128 character password. Create a student and sign in only after commit. Invalid or duplicate requests must leave the visitor signed out. | T01 |
| FR02 | A valid email and password opens the account. Failed credentials give a generic error. Logout clears the session. A protected page redirects a guest to sign-in. | T01 |
| FR03 | The operator can create a new administrator with a unique address from the CLI. A submitted role field cannot change the registration role. | T02 |
| FR04 | An owner can add, list, rename and delete courses with nonempty names and codes. New and reassigned codes are unique across owners ignoring case and surrounding spaces. A collision preserves existing data. Deleting a course removes dependent records. | T03 |
| FR05 | A student sees only enrolled courses in My Courses. Browse courses shows managed courses available for a request. Private legacy courses must stay out of the catalog. | T04 |
| FR06 | One student can have at most one pending request per course. Only that student can cancel it. An existing enrollment prevents another request. | T04 |
| FR07 | Only the course owner can approve or decline a pending request. Approval atomically replaces it with an enrollment. Declined applicants can reapply. Pending, cancelled and declined requests grant no access. | T04 |
| FR08 | Only the owner can view the roster or remove a member. A student can drop their own managed course. Either action revokes access immediately. Reapproval restores prior progress. | T05 |
| FR09 | Administrators can create, update and delete assignments on their own courses. A valid title is 1–200 trimmed characters. Require a real date and an authorized course. Moving the work to another course resets its completions. | T06 |
| FR10 | A student sees assignments only through an active enrollment. Each starts pending for that student. Toggling switches only their own status between Pending and Completed. | T06 |
| FR11 · P2 | Profile saves only the signed-in user's trimmed display name of 1–100 characters. Editing the name preserves email, role and password. | T07 |
| FR12 · P2 | Check the current password before accepting a different 8–128 character password matching confirmation. On success clear the current session. Reject the previous password on the next login. | T08 |
| FR13 · P2 | Search My Courses by a literal, case-insensitive substring of code or name. Clearing the search restores the authorized list. | T09 |
| FR14 · P2 | Sort the current results by name A–Z or Z–A. Equal names retain code order. Missing or unknown sort values use code order. | T09 |
| FR15 · P2 | Students can filter their own assignments by Pending, Completed or All. An unknown filter returns All. Filters do not affect other students or admin controls. | T10 |
| FR16 · P2 | Show students a separate overdue list of incomplete assignments dated strictly before today in Cairo. Due today, future and completed items must be excluded. | T10 |

## 4. Quality and operational requirements

| ID | Acceptance condition |
|---|---|
| NFR01 Access | Every write requires a valid CSRF token. Check the role and ownership or enrollment on the server. A missing token returns 400. Unauthorized roles receive 403 on restricted routes. Reject inaccessible records without exposing their contents. |
| NFR02 Credentials | Store only password hashes. Never commit secrets, database files or real student records. Use an independent persistent secret, secure cookies and HTTPS on the host. Changing a password clears the current session only. |
| NFR03 Integrity | Enforce foreign keys on every connection. Repeated startup must preserve requests and personal progress. Existing duplicate codes are preserved on migration. |
| NFR04 Usability | Forms identify their fields. Lists show an empty state. Destructive course actions and withdrawal prompt for confirmation. The interface shows the active role. |
| NFR05 Verification | Test with isolated databases. Every feature has a dedicated Git branch, meaningful commits and a reviewed PR before integration. Production publishing requires a successful main test job. |
| NFR06 Availability | Verify the public HTTPS home page from outside the developer machine, sign in, then confirm the same enrollment remains after redeployment. Record the URL, revision and run. |

## 5. Data and design

See [system models](diagrams/README.md) for entities, key constraints and interactions. Absence of a completion row means Pending. The original assignments.status column is retained for migration only. Existing private courses remain visible to the original student under the legacy migration. Each new feature reuses current storage.

## 6. Acceptance scenarios

**Enrollment.** A signed-in student selects a managed course. The owner sees a pending request. Before approval, the student cannot read or toggle work. On approval, the student refreshes and sees the published work. A second approval must fail. If declined, the student sees the decision and may submit again.

**Independent progress.** Two students join the same course. One marks an old task complete. Only that student loses it from the overdue list. Removing that student hides the work. Reapproval restores completion.

**Credential change.** A signed-in user tries an incorrect current password and retains access with the old credentials. After a valid replacement, the current session ends. Only the replacement password authenticates that user.

## 7. Release evidence

- **Live application:** https://campushubnu.pythonanywhere.com/
- **Source code:** https://github.com/abdelrahmanhesham2007/CampusHub
- **CI/CD evidence:** [GitHub Actions](https://github.com/abdelrahmanhesham2007/CampusHub/actions); automated testing and the production deployment workflow are configured.
- **Verification:** The previously recorded final integration run reported 55 passing pytest tests. See the [verification matrix](Test-Plan.md) for test cases and [milestones](Milestones.md) for release gates; update those records to reflect the final integrated revision.

A reachable public home page and successful automated workflow do not substitute for the documented end-to-end checks with separate administrator and student accounts, persistent data after redeployment, peer review evidence, or authentic team meeting records. Record the results of those checks rather than assuming they passed.

## 8. Document control

| Field | Value |
|---|---|
| Document | Software Requirements Specification (SRS) |
| Version | 1.0 |
| Last updated | 23 December 2026 |
| Scope | CampusHub Phase 2 release |
| Approval | Team review pending |
| Change summary | Updated release terminology, deployment references and evidence status; preserved FR01–FR16 and NFR01–NFR06 acceptance criteria. |
