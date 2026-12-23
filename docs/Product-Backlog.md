# CampusHub product backlog

[Live board](https://github.com/users/abdelrahmanhesham2007/projects/1/views/1) · [Issues](https://github.com/abdelrahmanhesham2007/CampusHub/issues) · [Release gates](Milestones.md)

Target implementation date 21 December 2026. Discussion 23 December. GitHub holds live status. P0 identifies core work and P1 identifies secondary work within this sprint. All six features count toward the planned minimum.

| Issue | Owner | Priority | User story | Acceptance | Branch |
|---|---|---|---|---|---|
| #27 | Abdelrahman | P0 | As a user I can correct my display name. | FR11, T07 |feature/profile-name |
| #28 | Abdelrahman | P0 | As a user I can replace my password after proving my identity. | FR12, T08 | feature/change-password |
| #29 | Ahmed | P0 | As a course user I can find a course by code or name. | FR13, T09 | feature/course-search-ahmed |
| #30 | Ahmed | P1 | As a course user I can order results alphabetically. | FR14, T09 |feature/course-sort-ahmed |
| #31 | Yousef | P0 | As a student I can focus on pending or completed tasks. | FR15, T10 | feature/assignment-filter-yousef |
| #32 | Yousef | P0 | As a student I can find missed deadlines separately. | FR16, T10 | feature/overdue-list-yousef |
| #33 | Abdelrahman | P0 | As an evaluator I can use a tested public release. | NFR05–06 | ci/delivery |
| #34 | Abdelrahman | P0 | As a reviewer I can trace each requirement to a design and test. | SRS, models, testing, Scrum evidence | docs/engineering |

### Definition of done

The assigned member implements and explains their change on the feature branch. Link the issue and implementation, exercise acceptance and failure cases, obtain a real peer review, pass CI, merge into main and update the board. A draft or passing test alone is insufficient. Recheck the six features together on the release revision.

### Earlier delivered scope

The Phase 1 feedback issues #11–14, #17, #21, #23 and #24 cover sign-in, roles, academic data management, code uniqueness, enrollment decisions and rosters. Those changes are the starting point for this sprint.
