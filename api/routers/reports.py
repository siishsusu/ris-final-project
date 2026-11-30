from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Query, Request
from pydantic import AwareDatetime, BeforeValidator

from .. import repository
from ..database import transaction
from ..schemas import Shortage

router = APIRouter()


def parse_iso_timestamp(value: str) -> datetime:
    # Pydantic also accepts epoch numbers. The public contract uses ISO 8601.
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


ReportTime = Annotated[AwareDatetime, BeforeValidator(parse_iso_timestamp)]


@router.get("/reports/shortages", response_model=list[Shortage])
def shortages(request: Request, as_of: Annotated[ReportTime | None, Query()] = None):
    with transaction(request, report=True) as conn:
        return repository.shortages(conn, as_of or datetime.now(timezone.utc))
