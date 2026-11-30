from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Request

from ..schemas import SaleReceipt, SaleRequest

from .. import repository
from ..database import transaction

router = APIRouter()


@router.post("/sales", status_code=201, response_model=SaleReceipt)
def create_sale(
    sale: SaleRequest,
    request: Request,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
):
    with transaction(request) as conn:
        return repository.create_sale(conn, key, sale)
