# ADR-001 — Store workflows and executions in PostgreSQL

## Context

In-memory records disappeared on restart. The API and worker now run in separate processes and need a common record of each workflow, its ordered nodes and its execution history. Node configuration varies by type.

## Decision

Use PostgreSQL for application data. SQLAlchemy repositories map rows to domain entities. Foreign keys link nodes and executions to workflows, and each node stores its settings in a JSON column.

The API saves each uploaded PDF on disk and stores the path on the execution record. Under Compose, the API and worker mount the same `uploads` volume. Redis carries [job messages](002-asynchronous-processing.md). The UI reads status, output and errors from PostgreSQL through the API.

## Alternatives considered

| Option | Trade-off for DocFlow |
| --- | --- |
| SQLite | Easy to set up locally, but coordinating concurrent writes from separate containers would require sharing a database file. |
| MongoDB | Flexible documents fit node configuration. PostgreSQL also supports JSON and gives us explicit relationships between workflows and runs. |
| MySQL | Also supports relational constraints. PostgreSQL's JSON query features fit the variation in node settings. |
| Handwritten SQL and migration scripts | More direct control over queries, with more mapping code and schema history to maintain. |

## Consequences

The API commits an execution before publishing its ID so a worker can read it immediately. Backups need to cover both PostgreSQL and the uploaded files.

The repository includes Alembic revisions for schema history. FastAPI currently calls SQLAlchemy `create_all` on startup to create missing tables. It does not upgrade existing tables. The Alembic environment still imports the old `infrastructure` package and needs repair before it can run against the current layout.
