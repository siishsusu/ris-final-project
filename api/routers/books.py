from typing import Annotated

from fastapi import APIRouter, Path, Request, Response

from .. import repository
from ..database import transaction
from ..schemas import LocationStock

router = APIRouter()


@router.get("/books/{id}/availability", response_model=list[LocationStock])
def availability(
    id: Annotated[int, Path(gt=0, le=2**63 - 1)], request: Request, response: Response
) -> list[LocationStock]:
    def load_from_primary():
        with transaction(request) as conn:
            return repository.availability(conn, id)

    cache = request.app.state.availability_cache
    if cache is None:
        stock, source = load_from_primary(), "postgresql"
    else:
        stock, source = cache.get_or_load(id, load_from_primary)
    response.headers["X-Availability-Source"] = source
    return stock
