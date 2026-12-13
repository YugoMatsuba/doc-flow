from unittest.mock import patch

import pytest

from worker import CeleryExecutionDispatcher, process_execution


@pytest.mark.asyncio
async def test_dispatch_publishes_only_execution_id():
    with patch.object(process_execution, "delay") as publish:
        await CeleryExecutionDispatcher().dispatch("exec-123")

    publish.assert_called_once_with("exec-123")
