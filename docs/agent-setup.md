# Working with coding agents

Start with [the repository rules](../CLAUDE.md). Use the [task template](spec-template.md) to describe a change, then check the relevant [architecture decisions](../README.md#architecture-decisions).

## Why the rules exist

| Area | Guidance | Reason |
| --- | --- | --- |
| Application layers | Keep request parsing in the API, coordination in services, business rules in the domain and external integrations in infrastructure. | The worker can reuse workflow processing without a browser or HTTP request. |
| Job dispatch | Pass an execution ID through `ExecutionDispatcher`. Configure Celery in [worker.py](../server/worker.py). | The API and worker run in separate processes. Database sessions and Python callables belong to the process that creates them. |
| Node extensions | Update both registries, the processor, the node type and client controls together. | The editor, validator and worker must agree on what a node accepts and returns. |
| Configuration | Check the local and Compose setup instructions when settings change. | Compose reads the root `.env` for interpolation. Local Python processes read `server/.env` when configured as described in the README. |
| Verification | Check syntax or build the changed component, then test the affected behavior. | A passing mock test alone cannot establish that Redis delivers work or that the worker can read uploaded files. |

## Review a change

1. Identify which behavior the user should observe and which services are involved.
2. Keep the implementation within the existing boundaries. Explain any change to an architectural decision in its ADR.
3. Follow the [verification steps](test-report.md) and report what passed, failed or remains unverified.
4. Review the README, configuration examples and tests for consistency. Exclude local credentials and generated files from the change.
