# DocFlow

DocFlow is a document workflow engine that turns uploaded PDFs into text, runs optional AI or formatting steps, and saves the results for later review. The React interface lets you define workflows, submit PDFs, and inspect execution history, results, and errors.

## Features

Build a reusable workflow by connecting nodes. For example, you can turn a meeting transcript into a list of action items.

```mermaid
flowchart LR
    PDF[/Meeting transcript PDF/] --> Extract["EXTRACT_TEXT<br/>Read the PDF"]
    Extract -->|Transcript| Format["FORMATTER<br/>Trim whitespace"]
    Format -->|Clean text| AI["GENERATIVE_AI<br/>List action items and owners"]
    AI --> Result[/Saved action list/]
```

Start with `EXTRACT_TEXT`. Formatting and AI steps are optional. Each node passes its output to the next, so you can also format the AI response before saving it.

- Validate node order, configuration, and input and output types before running.
- Upload a PDF and get an execution ID while processing continues in the background.
- Revisit an execution to check its status, read the result, or inspect an error.

## System Design

DocFlow runs as five services under Docker Compose. The frontend sends requests to FastAPI. The API saves each PDF and queues a job in Redis. A Celery worker reads the PDF, runs the workflow, and saves the result in PostgreSQL.

```mermaid
flowchart TB
    UI["React frontend · Nginx"] -->|Upload PDFs and check results| API[FastAPI]
    API -->|Queue execution ID| Redis[(Redis)]
    Redis -->|Deliver job| Worker[Celery worker]
    API -->|Save PDFs| Files[(Shared uploads)]
    Files -->|Read PDFs| Worker
    API <-->|Workflows and executions| DB[(PostgreSQL)]
    Worker <-->|Load workflow and save result| DB
    Worker -.->|Optional AI step| AI[OpenAI API]
```

The API and worker run the same backend image with different startup commands. They share the uploads volume. Only workflows with a `GENERATIVE_AI` node send text to OpenAI.

## Queue Workers vs. FastAPI Background Tasks

Both designs return an execution ID so the client can check the result later. The diagrams show where the workflow runs in each design.

### FastAPI BackgroundTasks (previous)

FastAPI registered the task in memory and ran it in the API process after sending the HTTP response. Restarting the API could interrupt the workflow.

```mermaid
sequenceDiagram
    participant Client as React / Client
    participant API as FastAPI Process
    participant DB as PostgreSQL

    Client->>API: POST /api/executions/ (PDF + workflow ID)
    API->>API: Save PDF and validate workflow
    API->>DB: Create and commit execution
    API->>API: Register workflow with BackgroundTasks.add_task()
    API-->>Client: 201 Created (execution ID)

    Note over API: Processing starts after the response
    API->>DB: Load execution and workflow
    API->>API: Read PDF and run workflow nodes
    API->>DB: Save result or error

    Client->>API: GET /api/executions/{id}
    API->>DB: Look up execution
    DB-->>API: Status and result or error
    API-->>Client: Execution details
```

### Redis and Celery worker (current)

FastAPI publishes a task to Redis. A separate Celery worker runs the workflow and can keep processing during an API restart.

```mermaid
sequenceDiagram
    participant Client as React / Client
    participant API as FastAPI Process
    participant DB as PostgreSQL
    participant Redis as Redis Process
    participant Worker as Celery Worker Process

    Worker->>Redis: Connect and wait for tasks
    Client->>API: POST /api/executions/ (PDF + workflow ID)
    API->>API: Save PDF and validate workflow
    API->>DB: Create and commit execution
    API->>Redis: Publish docflow.process_execution with execution ID

    par API responds
        API-->>Client: 201 Created (execution ID)
    and Worker processes the task
        Redis-->>Worker: Deliver task message
        Worker->>Worker: Look up registered function and call it with execution ID
        Worker->>DB: Load execution and workflow
        Worker->>Worker: Read PDF and run workflow nodes
        Worker->>DB: Save result or error
        Worker->>Redis: Wait for next task
    end

    Client->>API: GET /api/executions/{id}
    API->>DB: Look up execution
    DB-->>API: Status and result or error
    API-->>Client: Execution details
```

The API reports `RUNNING` while a job waits in Redis and while the worker processes it. Interrupted jobs have no automatic recovery in this version.

See [ADR-002](adr/002-asynchronous-processing.md) for the queue design and what happens if publishing or processing fails.

## Software Design

The frontend uses React, TypeScript, and Vite. It calls the FastAPI backend through a shared API client in `client/src/api.ts`. The backend separates HTTP handling, application logic, domain rules, and infrastructure.

| Layer | Responsibility |
| --- | --- |
| `server/api/` | FastAPI routes, request and response schemas, and dependency injection |
| `server/services/` | Workflow creation and validation, execution orchestration, and node processing |
| `server/domain/` | `Workflow`, `Node`, and `Execution` entities, validation rules, node specifications, and repository interfaces |
| `server/infra/` | SQLAlchemy repositories, PostgreSQL models, local file storage, and the OpenAI API client |

FastAPI injects SQLAlchemy repositories and a `CeleryExecutionDispatcher` into `ExecutionService`. The [worker](server/worker.py) opens its own database session and calls the same service to process the execution.

### Architecture decisions

| Area | Decisions |
| --- | --- |
| Data and processing | [PostgreSQL and file storage](adr/001-database-selection.md) · [Redis and Celery](adr/002-asynchronous-processing.md) |
| Backend | [Application layers](adr/003-software-architecture.md) · [Node processors](adr/004-node-expansion.md) |
| Client and API | [API resources](adr/005-api-design.md) · [Status updates](adr/006-realtime.md) · [Multiple PDFs](adr/007-multiple-pdf-input.md) |

## Supported Nodes

| Node | Input | Output | Configuration |
| --- | --- | --- | --- |
| `EXTRACT_TEXT` | PDF | Extracted text | Uses PyPDF2 to extract text |
| `GENERATIVE_AI` | Text | Generated text | Include `{{input}}` in the required `prompt` to pass in the previous node's text. Optional settings include `model`, `temperature` and `max_tokens`. |
| `FORMATTER` | Text | Formatted text | `format_type` supports `uppercase`, `lowercase`, `trim`, and `replace` |

## Getting Started

### Run with Docker Compose

Start Docker Desktop or Docker Engine with Compose, then run this from the repository root.

```bash
docker compose up --build --wait
```

Open [DocFlow](http://localhost:3000) or the [API docs](http://localhost:8000/docs). For AI workflows, set `OPENAI_API_KEY` in your shell or in a `.env` file beside `compose.yaml` before starting. Rebuild after changing application code.

| Service | Image | Purpose |
| --- | --- | --- |
| `frontend` | Built from `client/Dockerfile` | Nginx serves the React build and forwards `/api/` to FastAPI |
| `api` | Built from `server/Dockerfile` | Uvicorn runs FastAPI on port 8000 |
| `worker` | Same image as `api` | Celery consumes workflow jobs |
| `postgres` | `postgres:17-alpine` | Stores workflows and execution results |
| `redis` | `redis:7-alpine` | Holds queued jobs |

Compose starts a separate local database with development credentials. Existing host data stays separate. Docker volumes retain database files, Redis data and uploaded PDFs across restarts. The API and worker share the uploads volume.

```bash
docker compose ps
docker compose logs -f api worker
docker compose down
```

Use `Ctrl+C` to stop following logs. The final command stops and removes the containers while keeping the volumes.

## Run without Docker

You'll need Python, Node.js with npm, Redis, and a running PostgreSQL instance. An OpenAI API key is required when running workflows that use `GENERATIVE_AI`.

### 1. Set up the backend

Create a PostgreSQL database for DocFlow, then run:

```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `DATABASE_URL` and `DATABASE_URL_SYNC` in `server/.env` to point to your database. Set `OPENAI_API_KEY` if you plan to use the AI node.

Start the API. On a fresh database the API creates its tables at startup.

```bash
uvicorn main:app --reload --port 8000
```

The API is available at `http://localhost:8000`. Open Swagger UI at `http://localhost:8000/docs` to explore the endpoints.

### 2. Start Redis and the Celery worker

Start Redis in its own terminal if it isn't already running. On macOS you can install it with `brew install redis`.

```bash
redis-server
```

The API and worker use `REDIS_URL` from `server/.env`, defaulting to `redis://localhost:6379`. Start the worker in another terminal from the repository root.

```bash
cd server
source .venv/bin/activate
celery -A worker:celery_app worker --pool=solo --loglevel=info
```

Run the API and worker from the same `server/` directory so both can access the relative paths in `uploads/`. This worker processes one workflow at a time.

### 3. Start the frontend

In a separate terminal, run the following from the repository root:

```bash
cd client
npm install
npm run dev
```

Open `http://localhost:3000`.

## Run a workflow

1. Create a workflow and add `EXTRACT_TEXT` as the first node.
2. Add a `FORMATTER` node with `uppercase`, or add a `GENERATIVE_AI` node with a prompt.
3. Validate the workflow, then select one or more PDFs. The frontend submits each file separately and creates one execution per accepted PDF.
4. Open the execution details to view the status and output. Refresh the page if the execution is still running.

## API Reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/workflows/` | Create a workflow |
| `GET` | `/api/workflows/` | List workflows |
| `GET` | `/api/workflows/{workflow_id}` | Get a workflow and its nodes |
| `POST` | `/api/workflows/{workflow_id}/nodes` | Add a node |
| `GET` | `/api/workflows/{workflow_id}/validate` | Validate a workflow |
| `POST` | `/api/executions/?workflow_id={workflow_id}` | Start an execution with a PDF in the `multipart/form-data` field `file` |
| `GET` | `/api/executions/` | List executions |
| `GET` | `/api/executions/{execution_id}` | Get execution status, output, or error |

## Repository Structure

```text
.
├── adr/                    # Architecture decision records
├── compose.yaml            # Five services and their shared storage
├── client/                 # React, TypeScript, and Vite frontend
│   └── src/                # Screens, API client, and shared types
├── docs/                   # Project documentation and test report
└── server/                 # FastAPI backend
    ├── alembic/            # Database migrations
    ├── api/                # Routes, schemas, and dependency injection
    ├── domain/             # Entities, rules, specs, and repository interfaces
    ├── infra/              # Persistence, file storage, and external API client
    ├── services/           # Workflow and execution logic
    ├── tests/              # Unit and API tests
    ├── worker.py           # Celery dispatcher and worker task
    └── main.py             # FastAPI entry point
```

## Tests

From the repository root:

```bash
cd server
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

For unit test coverage:

```bash
python -m pytest tests/unit/ --cov=. --cov-report=term-missing
```

See the [test report](docs/test-report.md) for details.
