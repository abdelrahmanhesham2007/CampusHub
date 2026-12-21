# Release milestones

| Milestone | Target | Exit evidence |
|---|---|---|
| M1 · Baseline | 21 Dec 2026 | Merged #26, 41 passing tests and [CI run 46](https://github.com/abdelrahmanhesham2007/CampusHub/actions/runs/50807102966) |
| M2 · Individual features | 21 Dec 2026 | #27–32 implemented on six branches, each owner has two substantive contributions, peer reviews and green main |
| M3 · Release | 21 Dec 2026 | #33 verified HTTPS URL and deploy run, #34 SRS, models, backlog, tests and real meeting record |
| M4 · Discussion | 23 Dec 2026 morning | Each member demonstrates their two features, relevant tests, Git history and design decisions |

M1 is complete. The remaining dates are targets. Use the [board](https://github.com/users/abdelrahmanhesham2007/projects/1/views/1) and the actual CI run to verify completion.

Review dependencies in this order within each pair. Merge the parent using a merge commit, then confirm or retarget the child to main and rerun tests. Avoid deleting a parent branch while a child still targets it.

- #35 profile → #36 password
- #37 course search → #38 course sort
- #39 status filter → #40 overdue list

Review the deployment settings before integrating #41. Set up hosting before declaring the release live.
