from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from .database import lifespan
from .errors import ApiError, api_error_response, invalid_request
from .routers import books, health, reports, sales, shipments


app = FastAPI(title="BookFlow", lifespan=lifespan)
app.add_exception_handler(RequestValidationError, invalid_request)
app.add_exception_handler(ApiError, api_error_response)
app.include_router(health.router)
app.include_router(sales.router)
app.include_router(books.router)
app.include_router(shipments.router)
app.include_router(reports.router)
