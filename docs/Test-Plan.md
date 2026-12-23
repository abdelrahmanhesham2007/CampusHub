# Verification matrix

Run from a fresh checkout with Python 3.12, the dependencies from requirements.txt and an isolated virtual environment. Use `python -m pytest -q`. Fixtures use temporary SQLite files. The Flask test client exercises routing, forms and persistence. Course unit fixtures disable CSRF for focused checks. Authentication, enrollment and assignment integration tests exercise CSRF separately.

## Recorded runs

On 21 December the previously merged baseline had 41 passing cases. A local integration of the six Phase 2 implementation branches passed 49 tests in 42.12 seconds. This is a candidate result. Repeat on the final merged revision. GitHub Actions on each individual PR runs the tests present on that branch.

| Case | Inputs and expected result | Evidence |
|---|---|---|
| T01 | Register two users in one browser, try duplicate and invalid registrations, then log out. No wrong session survives. | tests/test_auth.py |
| T02 | Supply a forged role, create an admin from the CLI twice and repeat a migration. Expect student, duplicate rejection and intact progress. | tests/test_roles.py |
| T03 | Add CSCI313 as one owner. Try spaced lowercase copies from another owner during add and edit. Reject both. Same-code rename succeeds. | tests/test_courses.py |
| T04 | Request, cancel, decline and retry. Deny early assignment access and block approval of cancelled requests. Show private courses only to their owner. | tests/test_enrollment.py |
| T05 | Try a second admin, remove one member and reapprove. Preserve other members and individual progress. Drop one student only. | tests/test_enrollment.py |
| T06 | Create and edit work, reject invalid dates and malformed course IDs, toggle status with two accounts and verify deletion. | tests/test_assignments.py, tests/test_base.py |
| T07 | Submit a forged user ID, whitespace, 100 and 101 characters. Reject invalid names. Only the current account changes. | tests/test_auth.py · #27 |
| T08 | Wrong old password, mismatch, reuse, short or overlong replacement. Reject each. Valid replacement requires a fresh login. | tests/test_auth.py · #28 |
| T09 | Search by mixed case code, literal percent and name. Reset, reverse order and use an invalid sort. No cross-owner results. | tests/test_courses.py · #29, #30 |
| T10 | Toggle work for one student, filter both accounts, test yesterday, today and tomorrow. Exclude completed and inaccessible work. | tests/test_assignments.py · #31, #32 |

## Remaining manual release checks

1. On the public URL use separate browser sessions for an administrator and two students. Register, request, approve and test the completion example in the SRS.
2. Move an assignment to another managed course and verify previous completions are cleared. Check alphabetical order with two equal names and distinct codes.
3. Check keyboard navigation and readable controls at mobile width. Verify the new password on a fresh session.
4. Record the deployed revision. Redeploy, then verify the same enrollment and a previous completion. Capture the Actions URL and test date without personal data.

If a check fails, open a bug with reproduction steps, expected and actual behavior, affected revision and a regression test. Re-run the full suite before release. Passing test counts do not establish full coverage.

## Final Integration Test Results

- Revision: 66c0394
- Testing Framework: Pytest
- Total Tests: 55
- Passed: 55
- Failed: 0
- Execution Time: 10.82 seconds
- Result: PASSED

## CI/CD Verification

- Automated Testing: Passed
- Automated Deployment: Passed
- Hosting Platform: PythonAnywhere

[GitHub Actions Run](https://github.com/abdelrahmanhesham2007/CampusHub/actions/runs/51152932429)
