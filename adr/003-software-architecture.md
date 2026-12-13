# ADR-003 — Separate HTTP handling, application logic and persistence

## Context

Workflow editing, PDF uploads, AI requests and execution history change for different reasons. Keeping them in one router would make the worker depend on HTTP request handling.

## Decision

Use a layered architecture with domain entities, rules and repository interfaces. The API and Celery worker are separate entry points into the same application.

| Location | Responsibility |
| --- | --- |
| [API](../server/api/) | Parse requests, inject dependencies, coordinate uploads and return HTTP responses. |
| [Services](../server/services/) | Validate and create workflows, dispatch executions and run node processors. |
| [Domain](../server/domain/) | Define entities, state transitions, repository contracts, workflow rules and node specifications. |
| [Infrastructure](../server/infra/) | Implement repositories, file storage and the OpenAI client. |
| [Worker](../server/worker.py) | Configure Celery, implement the dispatcher and construct the worker's dependencies. |

[FastAPI dependencies](../server/api/dependencies.py) provide the request session and repositories. The worker creates fresh dependencies for each job. Both paths use `ExecutionService`. Its [dispatcher interface](../server/services/execution_dispatcher.py) accepts an execution ID.

## Alternatives considered

A single module would speed up the first endpoint but mix HTTP, persistence and processing. Strict Clean Architecture would add more adapters and data conversions than this application currently needs.

## Consequences

The dispatcher boundary allowed the [queue migration](002-asynchronous-processing.md) without changing the upload endpoint. The service still uses a SQLAlchemy session and API response types. Keep task transport code in the worker module and [node-specific logic](004-node-expansion.md) in processors to limit further growth of the service.
