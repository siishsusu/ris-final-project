import os
from contextlib import asynccontextmanager, contextmanager

import psycopg
from fastapi import FastAPI, Request
from psycopg_pool import ConnectionPool, PoolTimeout

from .errors import ApiError


# SQLSTATE contract shared with the database operations.
BUSINESS_ERRORS = {
    "BF001": (404, "not_found"),
    "BF002": (409, "insufficient_stock"),
    "BF003": (409, "idempotency_conflict"),
    "BF004": (422, "invalid_request"),
    "BF005": (409, "invalid_transition"),
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    dsn = os.getenv("DATABASE_URL")
    pool = ConnectionPool(dsn, min_size=0, max_size=4, timeout=3, open=False) if dsn else None
    app.state.pool = pool
    if pool is not None:
        pool.open()
    try:
        yield
    finally:
        if pool is not None:
            pool.close()


@contextmanager
def transaction(request: Request):
    pool = request.app.state.pool
    if pool is None:
        raise ApiError(503, "database_unavailable")
    try:
        with pool.connection() as conn:
            yield conn
    except (PoolTimeout, psycopg.OperationalError) as exc:
        raise ApiError(503, "database_unavailable") from exc
    except psycopg.Error as exc:
        if exc.sqlstate in BUSINESS_ERRORS:
            raise ApiError(*BUSINESS_ERRORS[exc.sqlstate]) from exc
        raise
