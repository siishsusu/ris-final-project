import os
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import FastAPI, Header, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool, PoolTimeout
from pydantic import BaseModel, Field


class SaleRequest(BaseModel):
    store_id: Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
    book_id: Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
    qty: Annotated[int, Field(strict=True, gt=0, le=2**31 - 1)]


class LocationStock(BaseModel):
    location_id: int
    qty: int


class SaleReceipt(BaseModel):
    sale_id: int


def error(status: int, code: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code}})


# SQLSTATE contract for the sale operation supplied by Member 1.
SALE_ERRORS = {
    "BF001": (404, "not_found"),
    "BF002": (409, "insufficient_stock"),
    "BF003": (409, "idempotency_conflict"),
    "BF004": (422, "invalid_request"),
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


app = FastAPI(title="BookFlow", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    return error(422, "invalid_request")


@app.get("/health")
def health(request: Request):
    pool = request.app.state.pool
    if pool is not None:
        try:
            with pool.connection() as conn:
                conn.execute("SELECT 1")
            return {"status": "ok"}
        except (PoolTimeout, psycopg.OperationalError):
            pass
    return error(503, "database_unavailable")


@app.post("/sales", status_code=201, response_model=SaleReceipt)
def create_sale(
    sale: SaleRequest,
    request: Request,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
):
    pool = request.app.state.pool
    if pool is None:
        return error(503, "database_unavailable")
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "SELECT create_sale(%s::uuid, %s::bigint, %s::bigint, %s::integer)",
                (key, sale.store_id, sale.book_id, sale.qty),
            ).fetchone()
            receipt = SaleReceipt(sale_id=row[0])
        # The pool context has committed the transaction at this point.
        return receipt
    except (PoolTimeout, psycopg.OperationalError):
        return error(503, "database_unavailable")
    except psycopg.Error as exc:
        if exc.sqlstate in SALE_ERRORS:
            return error(*SALE_ERRORS[exc.sqlstate])
        raise


@app.get("/books/{id}/availability", response_model=list[LocationStock])
def availability(id: Annotated[int, Path(gt=0, le=2**63 - 1)], request: Request):
    pool = request.app.state.pool
    if pool is None:
        return error(503, "database_unavailable")
    try:
        with pool.connection() as conn:
            rows = conn.execute(
                "SELECT location_id, qty FROM availability(%s::bigint) ORDER BY location_id",
                (id,),
            ).fetchall()
        return [LocationStock(location_id=location, qty=qty) for location, qty in rows]
    except (PoolTimeout, psycopg.OperationalError):
        return error(503, "database_unavailable")
    except psycopg.Error as exc:
        if exc.sqlstate == "BF001":
            return error(404, "not_found")
        raise
