import os
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID

import psycopg
from fastapi import FastAPI, Header, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool, PoolTimeout
from pydantic import BaseModel, Field, field_validator


EntityId = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
Quantity = Annotated[int, Field(strict=True, gt=0, le=2**31 - 1)]


class SaleRequest(BaseModel):
    store_id: EntityId
    book_id: EntityId
    qty: Quantity


class ShipmentItem(BaseModel):
    book_id: EntityId
    qty: Quantity


class Shipment(BaseModel):
    to_location_id: EntityId
    items: Annotated[list[ShipmentItem], Field(min_length=1)]

    @field_validator("items")
    @classmethod
    def canonical_items(cls, items: list[ShipmentItem]) -> list[ShipmentItem]:
        if len({item.book_id for item in items}) != len(items):
            raise ValueError("duplicate book in shipment")
        return sorted(items, key=lambda item: item.book_id)


class InboundShipment(Shipment):
    kind: Literal["inbound"]
    supplier_id: EntityId
    from_location_id: None = None


class TransferShipment(Shipment):
    kind: Literal["transfer"]
    from_location_id: EntityId
    supplier_id: None = None


class CreatedShipment(BaseModel):
    shipment_id: EntityId
    status: Literal["created"]


class DispatchedShipment(BaseModel):
    shipment_id: EntityId
    status: Literal["in_transit"]


class LocationStock(BaseModel):
    location_id: int
    qty: int


class SaleReceipt(BaseModel):
    sale_id: int


def error(status: int, code: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code}})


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
        if exc.sqlstate in BUSINESS_ERRORS:
            return error(*BUSINESS_ERRORS[exc.sqlstate])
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


@app.post("/shipments", status_code=201, response_model=CreatedShipment)
def create_shipment(
    shipment: Annotated[InboundShipment | TransferShipment, Field(discriminator="kind")],
    request: Request,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
):
    pool = request.app.state.pool
    if pool is None:
        return error(503, "database_unavailable")
    items = Jsonb([item.model_dump() for item in shipment.items])
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "SELECT shipment_id, status FROM create_shipment("
                "%s::uuid, %s::text, %s::bigint, %s::bigint, %s::bigint, %s::jsonb)",
                (key, shipment.kind, shipment.supplier_id, shipment.from_location_id,
                 shipment.to_location_id, items),
            ).fetchone()
            result = CreatedShipment(shipment_id=row[0], status=row[1])
        return result
    except (PoolTimeout, psycopg.OperationalError):
        return error(503, "database_unavailable")
    except psycopg.Error as exc:
        if exc.sqlstate in BUSINESS_ERRORS:
            return error(*BUSINESS_ERRORS[exc.sqlstate])
        raise


@app.post("/shipments/{id}/dispatch", response_model=DispatchedShipment)
def dispatch_shipment(
    id: Annotated[int, Path(gt=0, le=2**63 - 1)],
    request: Request,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
):
    pool = request.app.state.pool
    if pool is None:
        return error(503, "database_unavailable")
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "SELECT shipment_id, status FROM dispatch_shipment(%s::uuid, %s::bigint)",
                (key, id),
            ).fetchone()
            result = DispatchedShipment(shipment_id=row[0], status=row[1])
        return result
    except (PoolTimeout, psycopg.OperationalError):
        return error(503, "database_unavailable")
    except psycopg.Error as exc:
        if exc.sqlstate in BUSINESS_ERRORS:
            return error(*BUSINESS_ERRORS[exc.sqlstate])
        raise
