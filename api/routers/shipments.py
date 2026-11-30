from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Path, Request
from pydantic import Field

from .. import repository
from ..database import transaction
from ..schemas import (
    CreatedShipment, DispatchedShipment, InboundShipment, ReceivedShipment, TransferShipment,
)

router = APIRouter()


@router.post("/shipments", status_code=201, response_model=CreatedShipment)
def create_shipment(
    shipment: Annotated[InboundShipment | TransferShipment, Field(discriminator="kind")],
    request: Request,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
):
    with transaction(request) as conn:
        return repository.create_shipment(conn, key, shipment)


@router.post("/shipments/{id}/dispatch", response_model=DispatchedShipment)
def dispatch_shipment(
    id: Annotated[int, Path(gt=0, le=2**63 - 1)],
    request: Request,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
):
    with transaction(request) as conn:
        return repository.dispatch_shipment(conn, key, id)


@router.post("/shipments/{id}/receive", response_model=ReceivedShipment)
def receive_shipment(
    id: Annotated[int, Path(gt=0, le=2**63 - 1)],
    request: Request,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
):
    with transaction(request) as conn:
        return repository.receive_shipment(conn, key, id)
