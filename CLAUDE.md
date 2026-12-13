# DocFlow agent rules

## Working in this repository

Read the relevant implementation, [README](README.md) and [architecture decisions](README.md#architecture-decisions) before changing behavior. Identify the affected layers, keep changes focused and explain the reason for each design choice. Avoid unrelated renames, large refactors and backup files in deliverables.

## Responsibility boundaries

- Keep HTTP routing, schemas, dependency injection and response handling in `server/api/`. Keep business decisions in the services and domain.
- Coordinate workflow and execution use cases in `server/services/`. Prefer repository contracts for data access.
- Keep entities, enums, rules, node specifications and repository interfaces in `server/domain/`.
- Keep SQLAlchemy implementations, file storage and external API clients in `server/infra/`.
- Centralize client requests in `client/src/api.ts`. Keep screen behavior in `client/src/components/` and align TypeScript types with the API.

## Execution and node changes

Use `ExecutionDispatcher.dispatch(execution_id)` for scheduling. Keep Redis and Celery details in `server/worker.py`. The worker needs its own database session and access to the same PDF paths as the API. Preserve failure reporting and commit execution state changes. Review [ADR-002](adr/002-asynchronous-processing.md) when changing dispatch or recovery behavior.

For a new node, review `server/domain/enums/node_type.py`, `server/services/processors/`, `server/services/processors/registry.py`, `server/domain/specs/node_spec_registry.py` and the frontend selector. Validate node configuration in the processor and declare input and output types in the spec. Review `WorkflowRules` if compatibility changes. Avoid adding type-specific branches to the execution loop.

## Checks before handing off

1. Check changed endpoints, statuses and error messages against the UI and README.
2. Document new settings in the relevant example environment file and Compose configuration. Keep credentials out of source control.
3. Run the relevant checks below from the repository root and report failures. For database changes, review the [migration caveat](adr/001-database-selection.md#consequences).
4. Update tests and ADRs when behavior or design decisions change.

```bash
(cd server && python -m compileall -q api domain infra services main.py worker.py)
(cd server && python -m pytest tests/unit/ -q)
(cd client && npm run build)
docker compose config --quiet
```

Use the backend virtual environment and install development dependencies first. See the [test report](docs/test-report.md) for coverage and the queue smoke test.
