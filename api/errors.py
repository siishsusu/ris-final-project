from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status = status
        self.code = code


def error(status: int, code: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code}})


async def api_error_response(request: Request, exc: ApiError):
    return error(exc.status, exc.code)


async def invalid_request(request: Request, exc: Exception):
    return error(422, "invalid_request")
