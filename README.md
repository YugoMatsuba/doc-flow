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

## Queue Workers vs. FastAPI Background Tasks

Both designs let the API return an execution ID before the workflow finishes. The difference is where the document processing runs.

```mermaid
flowchart TB
    subgraph current["Current · FastAPI process"]
        API["Accept upload"] -->|After response| Task["BackgroundTasks<br/>Run workflow"]
    end
    subgraph proposed["Proposed · Queue and worker"]
        API2["FastAPI process<br/>Accept upload"] -->|Execution ID| Queue[(Job queue)]
        Queue --> Worker["Worker process<br/>Run workflow"]
    end
    Task -->|Save result or error| DB[(PostgreSQL)]
    Worker -->|Save result or error| DB
```

**Current design.** FastAPI saves the execution in PostgreSQL and schedules the workflow through `BackgroundTasks`. This keeps local setup simple. If the API process stops mid-run, processing can stop with the execution still marked `RUNNING`.

**Proposed design.** A queue-backed `ExecutionDispatcher` would enqueue the execution ID. A separate worker would load the execution, read the PDF, and run the nodes. Workers could scale independently and keep processing during API restarts. This adds a queue and worker to operate, and the worker needs access to the uploaded PDFs, which DocFlow currently stores on the API host.

See the [asynchronous processing decision](adr/002-asynchronous-processing.md) for the original trade-offs.

## Software Design

The frontend uses React, TypeScript, and Vite. It calls the FastAPI backend through a shared API client in `client/src/api.ts`. The backend separates HTTP handling, application logic, domain rules, and infrastructure.

| Layer | Responsibility |
| --- | --- |
| `server/api/` | FastAPI routes, request and response schemas, and dependency injection |
| `server/services/` | Workflow creation and validation, execution orchestration, and node processing |
| `server/domain/` | `Workflow`, `Node`, and `Execution` entities, validation rules, node specifications, and repository interfaces |
| `server/infra/` | SQLAlchemy repositories, PostgreSQL models, local file storage, and the OpenAI API client |

The services read and write data through `WorkflowRepository` and `ExecutionRepository`. FastAPI injects the SQLAlchemy implementations, which map between database records and domain entities. The same dependency setup supplies the `ExecutionDispatcher` implementation that schedules background work.

## Supported Nodes

| Node | Input | Output | Configuration |
| --- | --- | --- | --- |
| `EXTRACT_TEXT` | PDF | Extracted text | Uses PyPDF2 to extract text |
| `GENERATIVE_AI` | Text | Generated text | `prompt`, `model`, `temperature`, `max_tokens` |
| `FORMATTER` | Text | Formatted text | `format_type` supports `uppercase`, `lowercase`, `trim`, and `replace` |

## Getting Started

You'll need Python, Node.js with npm, and a running PostgreSQL instance. An OpenAI API key is required when running workflows that use `GENERATIVE_AI`.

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

Apply the Alembic migrations and start the API:

```bash
alembic upgrade head
uvicorn main:app --reload --port 8000
```

The API is available at `http://localhost:8000`. Open Swagger UI at `http://localhost:8000/docs` to explore the endpoints.

### 2. Start the frontend

In a separate terminal, run the following from the repository root:

```bash
cd client
npm install
npm run dev
```

Open `http://localhost:3000`.

### 3. Run a workflow

1. Create a workflow and add `EXTRACT_TEXT` as the first node.
2. Add a `FORMATTER` node with `uppercase`, or add a `GENERATIVE_AI` node with a prompt.
3. Validate the workflow, then upload a PDF from the execution screen.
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
    └── main.py             # FastAPI entry point
```

## Tests

From the repository root:

```bash
cd server
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest tests/unit/ -v
```

For coverage:

```bash
python -m pytest tests/unit/ --cov=. --cov-report=term-missing
```

See the [test report](docs/test-report.md) for details.
