import asyncio

from celery import Celery

from config.settings import settings
from infra.db.database import AsyncSessionLocal, async_engine
from infra.db.repositories.sqlalchemy_execution_repository import SQLAlchemyExecutionRepository
from infra.db.repositories.sqlalchemy_workflow_repository import SQLAlchemyWorkflowRepository
from services.execution_dispatcher import ExecutionDispatcher
from services.execution_service import ExecutionService

celery_app = Celery("docflow", broker=settings.REDIS_URL)


class CeleryExecutionDispatcher(ExecutionDispatcher):
    async def dispatch(self, execution_id: str) -> None:
        # Publishing to Redis is synchronous. Keep it off the API event loop.
        await asyncio.to_thread(process_execution.delay, execution_id)


@celery_app.task(name="docflow.process_execution", ignore_result=True)
def process_execution(execution_id: str) -> None:
    asyncio.run(_process_execution(execution_id))


async def _process_execution(execution_id: str) -> None:
    try:
        async with AsyncSessionLocal.begin() as session:
            service = ExecutionService(
                SQLAlchemyExecutionRepository(session),
                SQLAlchemyWorkflowRepository(session),
                CeleryExecutionDispatcher(),
                session,
            )
            await service.process_workflow_execution(execution_id)
    finally:
        # Each asyncio.run creates a new loop. Don't reuse connections across loops.
        await async_engine.dispose()
