from typing import Annotated

from fastapi import APIRouter, Path, Request

from ..schemas import LocationStock

from .. import repository
from ..database import transaction

router = APIRouter()


@router.get("/books/{id}/availability", response_model=list[LocationStock])
def availability(id: Annotated[int, Path(gt=0, le=2**63 - 1)], request: Request):
    with transaction(request) as conn:
        return repository.availability(conn, id)
