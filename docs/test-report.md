# DocFlow test report

## Results on 13 December 2026

| Check | Result | Scope |
| --- | --- | --- |
| Backend unit tests | 48 passed, 9 warnings | Python 3.11.9 with the project virtual environment |
| API tests | 10 passed, 19 failed | Local run with external services intentionally unavailable |
| Python compilation | Passed | API, domain, infrastructure, services and both entry points |
| Frontend production build | Passed with a warning | Vite reports mixed static and dynamic imports of `api.ts` |
| Compose configuration | Passed | Configuration validation only |

The API tests patch dependency functions, but FastAPI routes can retain the original dependency references. Some tests still attempt real database connections. The same 19 tests also failed in the earlier comparison against the pre-Celery code with a temporary PostgreSQL instance. The API suite needs working dependency overrides or an isolated integration environment.

## Unit coverage

| Component | Tests passed | Statement coverage | What the tests exercise |
| --- | ---: | ---: | --- |
| `WorkflowRules` | 10 | 95% | Node order, PDF input and adjacent type compatibility |
| `FormatterProcessor` | 19 | 94% | Uppercase, lowercase, trim, replacement and invalid settings |
| `ExecutionService` | 18 | 96% | Validation, dispatch, status updates, failures and filename handling |
| `worker.py` | 1 | 71% | Dispatch passes only the execution ID to the mocked Celery task |

The unit run measured **60% overall** across the files included by `--cov=.`, including test files. The worker test mocks `delay` and does not run a live broker or verify the worker's database transaction. Warnings include deprecated APIs and an unawaited mock in execution-service tests.

## Reproduce the checks

From the repository root with Python 3.11 and Node.js installed, run the following in a POSIX shell.

```bash
cd server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m compileall -q api domain infra services main.py worker.py
python -m pytest tests/unit -q --cov=. --cov-report=term-missing
```

For the API test run, use unreachable local endpoints to keep test requests away from application data. This reproduces the isolated run above.

```bash
DATABASE_URL=postgresql+asyncpg://localhost:1/docflow_test \
DATABASE_URL_SYNC=postgresql://localhost:1/docflow_test \
REDIS_URL=redis://localhost:1 python -m pytest tests/api -q
```

From the repository root, validate the frontend and Compose configuration.

```bash
(cd client && npm ci && npm run build)
docker compose config --quiet
```

## Queue smoke test

A previous Compose smoke test submitted a text PDF through the frontend proxy and retrieved `COMPLETED` with the extracted output `Hello queue`. A separate local test queued three jobs with the worker offline. After startup, the worker processed two valid PDFs and recorded `FAILED` for the invalid file. These were manual integration checks, separate from the unit suite.

To repeat the queue check, use a disposable development stack with no other active users.

1. [Start Compose](../README.md#run-with-docker-compose). Create a workflow with Extract Text and a Formatter configured with `{"format_type":"uppercase"}`.
2. Run `docker compose stop worker`. Upload a PDF containing selectable text. Confirm the execution appears as `RUNNING` while waiting.
3. Run `docker compose start worker` and follow `docker compose logs -f worker`. Refresh the execution page and confirm `COMPLETED` with uppercase text.
4. Verify failure handling with a malformed test PDF accepted by the upload endpoint. Check the error on the execution detail page.

The smoke test does not require an OpenAI key. Live AI generation, browser automation, crash recovery and load testing remain outside these checks.
