# ADR-002 — Run document workflows with Celery and Redis

## Context

PDF extraction and AI requests can outlast an HTTP request. Users need an execution ID promptly and must be able to retrieve the result later. The original FastAPI `BackgroundTasks` implementation kept pending work in the API process, so restarting that process could interrupt a run.

## Decision

Publish one Celery task per execution through Redis. Run the worker separately from FastAPI. Both processes use the same Python image and workflow code.

1. FastAPI saves the PDF. [ExecutionService](../server/services/execution_service.py) validates the workflow and commits a `RUNNING` execution to PostgreSQL.
2. The service calls `await dispatcher.dispatch(execution_id)`. [CeleryExecutionDispatcher](../server/worker.py) calls `process_execution.delay` in a thread so publishing does not block the API event loop.
3. Redis delivers the task named `docflow.process_execution`. Its only application argument is the execution ID. The Python handler lives in the worker image and the PDF stays on shared storage.
4. The API returns `201 Created` after submission. The worker may start before the client receives this response.
5. The worker opens its own database session, loads the execution and workflow, reads the PDF and runs the nodes in order. The session commits the final status and output or error.
6. Clients [retrieve the execution](006-realtime.md) from the API. Celery ignores the task return value.

## Alternatives considered

Running in the request would keep the client waiting through every node. FastAPI background tasks allowed an early response and required less setup. We replaced them so deployed workers can continue through API restarts and accept jobs published while the worker was offline.

## Operational consequences

The [Compose configuration](../compose.yaml) runs one worker with `--pool=solo`, so a second document can wait behind a long AI request. The API and worker need access to the same database, Redis broker and PDF paths.

| Event | Observable outcome |
| --- | --- |
| Worker offline, Redis available | Accepted jobs wait in Redis. Waiting and active executions both appear as `RUNNING`. |
| Publishing raises an exception | The service attempts to mark the execution `FAILED` and the API returns an error. |
| A node fails | Processing stops. The worker records `FAILED` with the node error. |
| All nodes succeed | The worker records `COMPLETED` and saves the last node's output. |
| API stops between commit and publication, or a worker dies mid-task | A record may remain `RUNNING`. DocFlow has no automatic reconciliation or application-level retry policy. |

The [README comparison](../README.md#queue-workers-vs-fastapi-background-tasks) shows the previous and current request flows.
