# Proposed development roadmap

This is an extension framework, not a confirmed assessment timetable.
Use the school's notification for weighting, dates and submission requirements.
The supplied Week 1 and revised Week 2 materials fix P1 to P4. Later stages
are proposed design checkpoints to help plan the rest of the term.

| Stage | Build focus | Evidence before moving on |
| --- | --- | --- |
| P1 | Environment, scaffold, first commit | Fresh setup, foundation tests, no tracked secrets. |
| P2 | Search helper | Five-key contract, blank/no-match/failure cases, combined tests. |
| P3 | Search route and template | Four search states, escaped output, readable forms. |
| P4 | Detail route and error pages | Valid detail, controlled 404/503, typed-input rejection. |
| Save and list | Parameterised SQL and watchlist | Save twice without duplication; restart preserves records. |
| Rate and review | Validation and database constraints | Boundaries, whole-number ratings, safe display, correct delete behaviour. |
| Query and summarise | Filters, ordering, aggregates and joins | Known test dataset with independently calculated expected results. |
| Relationships | Genres and a junction table | Valid relationships, duplicates prevented, migration strategy. |
| Security and privacy | Input handling, ownership decisions, review | Explicit threat cases, safe errors, secrets handling, limited collected data. |
| PWA | Manifest, caching and selected offline behaviour | Target-browser installation and documented offline/reconnection cases. |
| Recommendations | Approved external integration | Contract, schema validation, fake provider, cost and data boundaries. |
| Integration and evaluation | Fresh setup, review and explanation | A classmate reproduces the project; evidence matches requirements. |

## Keep later work manageable

Keep routes short enough to explain, but do not split a simple operation into
many layers without a reason. Add a database function for a coherent query.
Use `?` parameters for values instead of inserting user text into SQL strings.
Add a navigation link when its route exists. Preserve the completed P2 tests
as regression tests and add focused tests for each new behaviour.

Before changing the schema, plan how existing student data is preserved.
`CREATE TABLE IF NOT EXISTS` alone does not add a column or alter a constraint.
Before adding accounts, decide record ownership and authorisation. Before
adding a paid AI service, confirm school approval, limits, data handling and
provider interfaces. The starter does not make those future decisions for you.
