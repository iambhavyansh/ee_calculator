import asyncio
from concurrent.futures import TimeoutError as FuturesTimeoutError
import logging
import multiprocessing
from typing import Any, Dict, Optional
from pebble import ProcessPool, ProcessExpired

from backend.app.config import settings
from backend.app.core.errors import CalculationTimeoutException, CalculatorException
from backend.app.core.execution.worker import execute_calculator, worker_initializer

logger = logging.getLogger(__name__)


class ExecutionPoolManager:
    """
    Manages isolated, terminable worker process pools for synchronous and
    asynchronous calculations using pebble.ProcessPool with spawn context.
    """

    def __init__(self) -> None:
        self._sync_pool: Optional[ProcessPool] = None
        self._async_pool: Optional[ProcessPool] = None

    def start(self) -> None:
        """Starts both sync and async process pools with pre-warmed workers."""
        context = multiprocessing.get_context("spawn")
        if self._sync_pool is None:
            logger.info(
                "Starting sync worker pool with %d workers (spawn context)",
                settings.SYNC_WORKER_POOL_SIZE,
            )
            self._sync_pool = ProcessPool(
                max_workers=settings.SYNC_WORKER_POOL_SIZE,
                context=context,
                initializer=worker_initializer,
            )

        if self._async_pool is None:
            logger.info(
                "Starting async worker pool with %d workers (spawn context)",
                settings.ASYNC_WORKER_POOL_SIZE,
            )
            self._async_pool = ProcessPool(
                max_workers=settings.ASYNC_WORKER_POOL_SIZE,
                context=context,
                initializer=worker_initializer,
            )

    def shutdown(self) -> None:
        """Stops both process pools cleanly."""
        if self._sync_pool is not None:
            logger.info("Shutting down sync worker pool")
            self._sync_pool.close()
            self._sync_pool.join()
            self._sync_pool = None

        if self._async_pool is not None:
            logger.info("Shutting down async worker pool")
            self._async_pool.close()
            self._async_pool.join()
            self._async_pool = None

    async def _execute_on_pool(
        self,
        pool: ProcessPool,
        calculator_id: str,
        payload: Dict[str, Any],
        timeout_sec: float,
    ) -> Dict[str, Any]:
        """Dispatches a calculation onto a specific ProcessPool with hard timeout."""
        future = pool.schedule(
            execute_calculator,
            args=[calculator_id, payload],
            timeout=timeout_sec,
        )

        try:
            return await asyncio.to_thread(future.result)
        except asyncio.CancelledError:
            future.cancel()
            raise
        except FuturesTimeoutError:
            logger.warning(
                "Calculation for %s timed out after %.2fs (worker terminated)",
                calculator_id,
                timeout_sec,
            )
            timeout_display = (
                int(timeout_sec) if timeout_sec >= 1 else round(timeout_sec, 2)
            )
            raise CalculationTimeoutException(
                message=f"Calculation exceeded timeout limit of {timeout_display} seconds."
            )
        except ProcessExpired as e:
            logger.error("Worker process expired unexpectedly during %s: %s", calculator_id, e)
            raise CalculatorException(
                code="INTERNAL_ERROR",
                message="Worker process died unexpectedly during calculation.",
                status_code=500,
            )
        except CalculatorException:
            raise
        except Exception as e:
            logger.exception("Error during execution of %s: %s", calculator_id, e)
            raise

    async def execute_sync(
        self,
        calculator_id: str,
        payload: Dict[str, Any],
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Dispatches a synchronous calculation to the isolated sync worker pool."""
        if self._sync_pool is None:
            self.start()
        assert self._sync_pool is not None
        timeout_sec = (
            float(timeout) if timeout is not None else float(settings.SYNC_TIMEOUT_SECONDS)
        )
        return await self._execute_on_pool(
            self._sync_pool, calculator_id, payload, timeout_sec
        )

    async def execute_async(
        self,
        calculator_id: str,
        payload: Dict[str, Any],
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Dispatches an asynchronous job task to the isolated async worker pool."""
        if self._async_pool is None:
            self.start()
        assert self._async_pool is not None
        timeout_sec = (
            float(timeout) if timeout is not None else float(settings.ASYNC_TIMEOUT_SECONDS)
        )
        return await self._execute_on_pool(
            self._async_pool, calculator_id, payload, timeout_sec
        )


execution_pool_manager = ExecutionPoolManager()
