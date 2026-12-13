from io import BytesIO

from domain.entities.execution import Execution, ExecutionStatus
from errors import NotFoundError, ValidationError


class TestExecutionsAPI:
    """Test cases for Executions API endpoints"""

    def test_start_execution_success(self, client, execution_service, file_storage):
        """Test successful execution start"""
        execution = Execution.create(workflow_id="test-workflow", input_file_path="test.pdf")
        execution.id = "test-execution-id"
        execution_service.start_execution.return_value = execution

        # Create test PDF file
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n>>\nendobj\nxref\n0 1\ntrailer\n<<\n/Root 1 0 R\n>>\nstartxref\n%%EOF"
        pdf_file = ("test.pdf", BytesIO(pdf_content), "application/pdf")

        response = client.post(
            "/api/executions/",
            params={"workflow_id": "test-workflow"},
            files={"file": pdf_file}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == "test-execution-id"
        assert data["workflow_id"] == "test-workflow"
        assert data["status"] == ExecutionStatus.RUNNING.value
        assert data["input_file_path"] == "test.pdf"

        file_storage.save_pdf_file.assert_awaited_once()
        execution_service.start_execution.assert_awaited_once_with("test-workflow", "/tmp/test.pdf")

    def test_start_execution_workflow_not_found(self, client, execution_service, file_storage):
        """Test execution start when workflow not found"""
        execution_service.start_execution.side_effect = NotFoundError("Workflow not found")

        # Create test PDF file
        pdf_content = b"%PDF-1.4\ntest content"
        pdf_file = ("test.pdf", BytesIO(pdf_content), "application/pdf")

        response = client.post(
            "/api/executions/",
            params={"workflow_id": "nonexistent-workflow"},
            files={"file": pdf_file}
        )

        assert response.status_code == 404
        assert "Workflow not found" in response.json()["detail"]

        # Should delete uploaded file on error
        file_storage.delete_file.assert_called_once_with("/tmp/test.pdf")

    def test_start_execution_validation_error(self, client, execution_service, file_storage):
        """Test execution start with workflow validation error"""
        validation_error = ValidationError(
            "Workflow is invalid",
            errors=["Workflow must have at least one node"]
        )
        execution_service.start_execution.side_effect = validation_error

        # Create test PDF file
        pdf_content = b"%PDF-1.4\ntest content"
        pdf_file = ("test.pdf", BytesIO(pdf_content), "application/pdf")

        response = client.post(
            "/api/executions/",
            params={"workflow_id": "invalid-workflow"},
            files={"file": pdf_file}
        )

        assert response.status_code == 400
        data = response.json()["detail"]
        assert data["message"] == "Workflow is invalid"
        assert "Workflow must have at least one node" in data["errors"]

        # Should delete uploaded file on error
        file_storage.delete_file.assert_called_once_with("/tmp/test.pdf")

    def test_start_execution_server_error(self, client, execution_service, file_storage):
        """Test execution start with server error"""
        execution_service.start_execution.side_effect = Exception("Database error")

        # Create test PDF file
        pdf_content = b"%PDF-1.4\ntest content"
        pdf_file = ("test.pdf", BytesIO(pdf_content), "application/pdf")

        response = client.post(
            "/api/executions/",
            params={"workflow_id": "test-workflow"},
            files={"file": pdf_file}
        )

        assert response.status_code == 500
        assert "Failed to start execution" in response.json()["detail"]

        # Should delete uploaded file on error
        file_storage.delete_file.assert_called_once_with("/tmp/test.pdf")

    def test_start_execution_file_storage_error(self, client, file_storage):
        """Test execution start when file storage fails"""
        file_storage.save_pdf_file.side_effect = Exception("Storage error")

        # Create test PDF file
        pdf_content = b"%PDF-1.4\ntest content"
        pdf_file = ("test.pdf", BytesIO(pdf_content), "application/pdf")

        response = client.post(
            "/api/executions/",
            params={"workflow_id": "test-workflow"},
            files={"file": pdf_file}
        )

        assert response.status_code == 500
        assert "Failed to start execution" in response.json()["detail"]

    def test_start_execution_missing_workflow_id(self, client):
        """Test execution start without workflow_id parameter"""
        # Create test PDF file
        pdf_content = b"%PDF-1.4\ntest content"
        pdf_file = ("test.pdf", BytesIO(pdf_content), "application/pdf")

        response = client.post(
            "/api/executions/",
            files={"file": pdf_file}
        )

        assert response.status_code == 422  # Validation error
        assert "detail" in response.json()

    def test_start_execution_missing_file(self, client):
        """Test execution start without file upload"""
        response = client.post(
            "/api/executions/",
            params={"workflow_id": "test-workflow"}
        )

        assert response.status_code == 422  # Validation error
        assert "detail" in response.json()

    def test_start_execution_non_pdf_file(self, client):
        """Test execution start with non-PDF file"""
        # Create test text file
        text_content = b"This is not a PDF"
        text_file = ("test.txt", BytesIO(text_content), "text/plain")

        response = client.post(
            "/api/executions/",
            params={"workflow_id": "test-workflow"},
            files={"file": text_file}
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "Only PDF files are supported"

    def test_list_executions_success(self, client, execution_service):
        """Test successful execution listing"""
        # Create mock executions
        execution1 = Execution.create(workflow_id="workflow-1")
        execution1.id = "execution-1"
        execution2 = Execution.create(workflow_id="workflow-2")
        execution2.id = "execution-2"
        execution2.complete_execution("processed output")

        execution_service.list_executions.return_value = [execution1, execution2]

        response = client.get("/api/executions/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["id"] == "execution-1"
        assert data[0]["status"] == ExecutionStatus.RUNNING.value
        assert data[1]["id"] == "execution-2"
        assert data[1]["status"] == ExecutionStatus.COMPLETED.value
        assert data[1]["output_data"] == "processed output"

        execution_service.list_executions.assert_awaited_once_with(limit=20, offset=0)

    def test_list_executions_with_pagination(self, client, execution_service):
        """Test execution listing with custom pagination parameters"""
        execution_service.list_executions.return_value = []

        response = client.get("/api/executions/?limit=10&offset=5")

        assert response.status_code == 200
        execution_service.list_executions.assert_awaited_once_with(limit=10, offset=5)

    def test_get_execution_success(self, client, execution_service):
        """Test successful execution retrieval"""
        execution_id = "test-execution-id"
        execution = Execution.create(workflow_id="test-workflow")
        execution.id = execution_id
        execution.complete_execution("final output")

        execution_service.get_execution.return_value = execution

        response = client.get(f"/api/executions/{execution_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == execution_id
        assert data["workflow_id"] == "test-workflow"
        assert data["status"] == ExecutionStatus.COMPLETED.value
        assert data["output_data"] == "final output"

        execution_service.get_execution.assert_awaited_once_with(execution_id)

    def test_get_execution_not_found(self, client, execution_service):
        """Test getting non-existent execution"""
        execution_service.get_execution.return_value = None

        execution_id = "nonexistent-execution"
        response = client.get(f"/api/executions/{execution_id}")

        assert response.status_code == 404
        assert "Execution not found" in response.json()["detail"]

        execution_service.get_execution.assert_awaited_once_with(execution_id)

    def test_get_execution_failed_status(self, client, execution_service):
        """Test getting execution with failed status"""
        execution_id = "failed-execution-id"
        execution = Execution.create(workflow_id="test-workflow")
        execution.id = execution_id
        execution.fail_execution("Processing failed due to invalid input")

        execution_service.get_execution.return_value = execution

        response = client.get(f"/api/executions/{execution_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == execution_id
        assert data["status"] == ExecutionStatus.FAILED.value
        assert data["error_message"] == "Processing failed due to invalid input"
        assert data["output_data"] is None

    def test_input_file_path_security(self, client, mock_execution_repository):
        """Exercise the real service conversion from stored path to public filename."""
        execution = Execution.create(workflow_id="test-workflow", input_file_path="uploads/private/test.pdf")
        mock_execution_repository.get_by_id.return_value = execution

        response = client.get(f"/api/executions/{execution.id}")

        assert response.status_code == 200
        assert response.json()["input_file_path"] == "test.pdf"
        mock_execution_repository.get_by_id.assert_awaited_once_with(execution.id)
