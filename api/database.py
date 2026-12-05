import os
from contextlib import ExitStack, asynccontextmanager, contextmanager

import psycopg
from fastapi import FastAPI, Request
from psycopg_pool import ConnectionPool, PoolTimeout

from .availability_cache import open_availability_cache
from .errors import ApiError


# SQLSTATE contract shared with the database operations.
BUSINESS_ERRORS = {
    "BF001": (404, "not_found"),
    "BF002": (409, "insufficient_stock"),
    "BF003": (409, "idempotency_conflict"),
    "BF004": (422, "invalid_request"),
    "BF005": (409, "invalid_transition"),
}


def _open_pool(stack: ExitStack, variable: str, *, check=None):
    dsn = os.getenv(variable)
    if not dsn:
        return None
    pool = ConnectionPool(
        dsn,
        min_size=0,
        max_size=int(os.getenv("DB_POOL_MAX", "4")),
        timeout=3,
        open=False,
        check=check,
    )
    return stack.enter_context(pool)


@asynccontextmanager
async def lifespan(app: FastAPI):
    with ExitStack() as stack:
        app.state.pool = _open_pool(stack, "DATABASE_URL")
        app.state.report_pool = _open_pool(stack, "REPORT_DATABASE_URL", check=ConnectionPool.check_connection)
        app.state.availability_cache = open_availability_cache(stack)
        yield


@contextmanager
def transaction(request: Request, *, report: bool = False):
    if report:
        pool = request.app.state.report_pool
        unavailable = "report_database_unavailable"
    else:
        pool = request.app.state.pool
        unavailable = "database_unavailable"
    if pool is None:
        raise ApiError(503, unavailable)
    try:
        with pool.connection() as conn:
            yield conn
    except (PoolTimeout, psycopg.OperationalError) as exc:
        raise ApiError(503, unavailable) from exc
    except psycopg.Error as exc:
        if exc.sqlstate in BUSINESS_ERRORS:
            raise ApiError(*BUSINESS_ERRORS[exc.sqlstate]) from exc
        raise
    