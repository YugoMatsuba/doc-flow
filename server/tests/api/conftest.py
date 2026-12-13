from unittest.mock import AsyncMock, create_autospec

import pytest
from fastapi.testclient import TestClient

from api.dependencies import (
    get_execution_dispatcher,
    get_execution_repository,
    get_execution_service,
    get_workflow_service,
)
from api.routers.executions import get_file_storage
from infra.db.database import get_db_session
from infra.storage.file_storage import FileStorage
from main import app
from services.execution_service import ExecutionService
from services.workflow_service import WorkflowService


@pytest.fixture
def client(
    monkeypatch, mock_db_session, mock_execution_repository, mock_execution_dispatcher, tmp_path
):
    # Override the callables captured by Depends when the routes were registered.
    overrides = app.dependency_overrides
    monkeypatch.setitem(overrides, get_db_session, lambda: mock_db_session)
    monkeypatch.setitem(overrides, get_execution_repository, lambda: mock_execution_repository)
    monkeypatch.setitem(overrides, get_execution_dispatcher, lambda: mock_execution_dispatcher)
    monkeypatch.setitem(overrides, get_file_storage, lambda: FileStorage(str(tmp_path)))

    # The application startup hook creates database tables.
    monkeypatch.setattr("main.create_tables", AsyncMock())
    with TestClient(app) as client:
        yield client


@pytest.fixture
def workflow_service(monkeypatch):
    service = create_autospec(WorkflowService, instance=True)
    monkeypatch.setitem(app.dependency_overrides, get_workflow_service, lambda: service)
    return service


@pytest.fixture
def execution_service(monkeypatch):
    service = create_autospec(ExecutionService, instance=True)
    monkeypatch.setitem(app.dependency_overrides, get_execution_service, lambda: service)
    return service


@pytest.fixture
def file_storage(client, monkeypatch):
    storage = create_autospec(FileStorage, instance=True)
    storage.save_pdf_file.return_value = "/tmp/test.pdf"
    monkeypatch.setitem(app.dependency_overrides, get_file_storage, lambda: storage)
    return storage
