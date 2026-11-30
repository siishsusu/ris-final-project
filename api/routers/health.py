from fastapi import APIRouter, Request

from .. import repository
from ..database import transaction

router = APIRouter()


@router.get("/health")
def health(request: Request):
    with transaction(request) as conn:
        repository.health(conn)
    return {"status": "ok"}
