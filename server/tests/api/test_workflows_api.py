from domain.enums.node_type import NodeType
from domain.entities.workflow import Workflow
from domain.entities.node import Node


class TestWorkflowsAPI:
    """Test cases for Workflows API endpoints"""

    def test_create_workflow_success(self, client, mock_db_session, workflow_service):
        """Test successful workflow creation"""
        # Create mock workflow response
        workflow = Workflow.create("Test Workflow", "Test description")
        workflow_service.create_workflow.return_value = workflow

        request_data = {
            "name": "Test Workflow",
            "description": "Test description"
        }

        response = client.post("/api/workflows/", json=request_data)

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Workflow"
        assert data["description"] == "Test description"
        assert "id" in data
        assert data["is_active"] == True
        assert data["nodes"] == []

        workflow_service.create_workflow.assert_awaited_once()
        mock_db_session.commit.assert_awaited_once()

    def test_create_workflow_server_error(self, client, workflow_service):
        """Test workflow creation with server error"""
        workflow_service.create_workflow.side_effect = Exception("Database error")

        request_data = {
            "name": "Test Workflow"
        }

        response = client.post("/api/workflows/", json=request_data)

        assert response.status_code == 500
        assert response.json()["detail"] == "Failed to create workflow"

    def test_list_workflows_success(self, client, workflow_service):
        """Test successful workflow listing"""
        # Create mock workflows
        workflow1 = Workflow.create("Workflow 1")
        workflow2 = Workflow.create("Workflow 2")
        workflow_service.list_workflows.return_value = [workflow1, workflow2]

        response = client.get("/api/workflows/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["name"] == "Workflow 1"
        assert data[1]["name"] == "Workflow 2"

        workflow_service.list_workflows.assert_awaited_once()

    def test_list_workflows_server_error(self, client, workflow_service):
        """Test workflow listing with server error"""
        workflow_service.list_workflows.side_effect = Exception("Database error")

        response = client.get("/api/workflows/")

        assert response.status_code == 500
        assert response.json()["detail"] == "Failed to list workflows"

    def test_get_workflow_success(self, client, workflow_service):
        """Test successful workflow retrieval"""
        workflow_id = "test-workflow-id"
        workflow = Workflow.create("Test Workflow")
        workflow.id = workflow_id

        # Add a node to the workflow
        node = Node.create(
            name="Test Node",
            node_type=NodeType.EXTRACT_TEXT,
            configuration={},
            workflow_id=workflow_id,
            order=0
        )
        workflow.nodes.append(node)

        workflow_service.get_workflow.return_value = workflow

        response = client.get(f"/api/workflows/{workflow_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == workflow_id
        assert data["name"] == "Test Workflow"
        assert len(data["nodes"]) == 1
        assert data["nodes"][0]["name"] == "Test Node"
        assert data["nodes"][0]["node_type"] == "EXTRACT_TEXT"

        workflow_service.get_workflow.assert_awaited_once_with(workflow_id)

    def test_get_workflow_not_found(self, client, workflow_service):
        """Test getting non-existent workflow"""
        workflow_service.get_workflow.return_value = None

        workflow_id = "nonexistent-workflow"
        response = client.get(f"/api/workflows/{workflow_id}")

        assert response.status_code == 404
        assert response.json()["detail"] == "Workflow not found"

    def test_add_node_success(self, client, mock_db_session, workflow_service):
        """Test successful node addition"""
        workflow_id = "test-workflow-id"
        node = Node.create(
            name="Test Node",
            node_type=NodeType.FORMATTER,
            configuration={"format_type": "uppercase"},
            workflow_id=workflow_id,
            order=0
        )

        workflow_service.add_node.return_value = node

        request_data = {
            "name": "Test Node",
            "node_type": "FORMATTER",
            "configuration": {"format_type": "uppercase"},
            "order": 0
        }

        response = client.post(f"/api/workflows/{workflow_id}/nodes", json=request_data)

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Node"
        assert data["node_type"] == "FORMATTER"
        assert data["configuration"]["format_type"] == "uppercase"
        assert data["order"] == 0

        workflow_service.add_node.assert_awaited_once()
        mock_db_session.commit.assert_awaited_once()

    def test_add_node_workflow_not_found(self, client, workflow_service):
        """Test adding node to non-existent workflow"""
        workflow_service.add_node.return_value = None

        workflow_id = "nonexistent-workflow"
        request_data = {
            "name": "Test Node",
            "node_type": "FORMATTER",
            "configuration": {"format_type": "uppercase"}
        }

        response = client.post(f"/api/workflows/{workflow_id}/nodes", json=request_data)

        assert response.status_code == 404
        assert response.json()["detail"] == "Workflow not found"

    def test_add_node_invalid_configuration(self, client, workflow_service):
        """Test adding node with invalid configuration"""
        workflow_service.add_node.side_effect = ValueError("Invalid node configuration")

        workflow_id = "test-workflow-id"
        request_data = {
            "name": "Test Node",
            "node_type": "FORMATTER",
            "configuration": {"invalid_key": "value"}
        }

        response = client.post(f"/api/workflows/{workflow_id}/nodes", json=request_data)

        assert response.status_code == 400
        assert "Invalid node configuration" in response.json()["detail"]

    def test_add_node_server_error(self, client, workflow_service):
        """Test adding node with server error"""
        workflow_service.add_node.side_effect = Exception("Database error")

        workflow_id = "test-workflow-id"
        request_data = {
            "name": "Test Node",
            "node_type": "FORMATTER",
            "configuration": {"format_type": "uppercase"}
        }

        response = client.post(f"/api/workflows/{workflow_id}/nodes", json=request_data)

        assert response.status_code == 500
        assert response.json()["detail"] == "Failed to add node"

    def test_validate_workflow_valid(self, client, workflow_service):
        """Test validation of valid workflow"""
        workflow_service.validate_workflow.return_value = []  # No errors

        workflow_id = "test-workflow-id"
        response = client.get(f"/api/workflows/{workflow_id}/validate")

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == True
        assert data["errors"] == []

        workflow_service.validate_workflow.assert_awaited_once_with(workflow_id)

    def test_validate_workflow_invalid(self, client, workflow_service):
        """Test validation of invalid workflow"""
        workflow_service.validate_workflow.return_value = ["Workflow must have at least one node"]

        workflow_id = "test-workflow-id"
        response = client.get(f"/api/workflows/{workflow_id}/validate")

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == False
        assert len(data["errors"]) == 1
        assert "must have at least one node" in data["errors"][0]

    def test_validate_workflow_not_found(self, client, workflow_service):
        """Test validation of non-existent workflow"""
        workflow_service.validate_workflow.return_value = ["Workflow not found"]

        workflow_id = "nonexistent-workflow"
        response = client.get(f"/api/workflows/{workflow_id}/validate")

        assert response.status_code == 404
        assert response.json()["detail"] == "Workflow not found"

    def test_create_workflow_invalid_request_body(self, client):
        """Test creating workflow with invalid request body"""
        # Missing required name field
        request_data = {
            "description": "Test description"
        }

        response = client.post("/api/workflows/", json=request_data)

        assert response.status_code == 422  # Validation error
        assert "detail" in response.json()

    def test_add_node_invalid_node_type(self, client):
        """Test adding node with invalid node type"""
        workflow_id = "test-workflow-id"
        request_data = {
            "name": "Test Node",
            "node_type": "INVALID_TYPE",
            "configuration": {}
        }

        response = client.post(f"/api/workflows/{workflow_id}/nodes", json=request_data)

        assert response.status_code == 422  # Validation error
        assert "detail" in response.json()
