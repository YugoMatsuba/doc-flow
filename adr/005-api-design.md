# ADR-005 — Separate workflows from executions in the HTTP API

## Context

A workflow is a reusable definition. Each upload creates an execution with its own ID, file, timestamps, status and result. One workflow can have many executions.

## Decision

Expose two REST resources. The [API reference](../README.md#api-reference) lists the routes.

- [Workflows](../server/api/routers/workflows.py) support creation, listing, lookup, adding nodes and validation.
- [Executions](../server/api/routers/executions.py) support submission, listing and lookup by execution ID.

Submit `POST /api/executions/?workflow_id={workflow_id}` with a single multipart field named `file`. The query parameter identifies the workflow while the request body carries the PDF. A successful `201 Created` response identifies the accepted execution. Use `GET /api/executions/{execution_id}` for its latest state.

## Alternatives and consequences

A command such as `POST /workflows/{id}/run` would be simple to call, but clients still need a stable way to look up results and history. Making executions a resource gives each upload a URL that remains useful after the browser closes.

The client stores the execution ID. The [Celery task](002-asynchronous-processing.md) and broker stay internal. Cancellation and retry endpoints are outside the current API.
