# Release milestones

| Milestone | Target | Exit evidence |
|---|---|---|
| M1 · Baseline | 21 Dec 2026 |Completed |
| M2 · Individual features | 21 Dec 2026 |Implemented and merged, review evidence pending |
| M3 · Release | 21 Dec 2026 | Deployed, final documentation checks pending |
| M4 · Discussion | 23 Dec 2026 morning | Each member demonstrates their two features, relevant tests, Git history and design decisions |

M1 is complete. The remaining dates are targets. Use the [board](https://github.com/users/abdelrahmanhesham2007/projects/1/views/1) and the actual CI run to verify completion.

Review dependencies in this order within each pair. Merge the parent using a merge commit, then confirm or retarget the child to main and rerun tests. Avoid deleting a parent branch while a child still targets it.

- #35 profile → #36 password
- #47 course search → #48 course sort
- #39 status filter → #51 overdue list

https://github.com/abdelrahmanhesham2007/CampusHub/actions/runs/51152932429
