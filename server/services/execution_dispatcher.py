from abc import ABC, abstractmethod


class ExecutionDispatcher(ABC):
    """Application-facing interface for scheduling execution processing."""

    @abstractmethod
    async def dispatch(self, execution_id: str) -> None:
        """Schedule asynchronous processing for the given execution."""
