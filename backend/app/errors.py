from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status = status
        self.code = code
        self.message = message


class FieldError(BaseModel):
    field: str
    code: str
    message: str


def temporarily_unavailable() -> ApiError:
    return ApiError(503, "TEMPORARILY_UNAVAILABLE", "The service is temporarily unavailable.")


class ErrorDetail(BaseModel):
    code: str
    message: str
    fields: list[FieldError]


class ErrorResponse(BaseModel):
    error: ErrorDetail


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            content={"error": {"code": exc.code, "message": exc.message, "fields": []}},
            headers={"WWW-Authenticate": "Bearer"} if exc.status == 401 else None,
        )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        code, message = {
            404: ("NOT_FOUND", "Resource not found."),
            405: ("METHOD_NOT_ALLOWED", "Method not allowed."),
        }.get(exc.status_code, ("HTTP_ERROR", HTTPStatus(exc.status_code).phrase))
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": message, "fields": []}},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        fields = []
        for error in exc.errors():
            location = error["loc"]
            if location and location[0] == "body":
                location = location[1:]
            fields.append(
                {
                    "field": ".".join(str(part) for part in location),
                    "code": "invalid",
                    "message": "Invalid value.",
                }
            )
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Some fields are invalid.",
                    "fields": fields,
                }
            },
        )

    # Catch database exceptions inside ExceptionMiddleware so server middleware
    # does not re-raise and log driver diagnostics containing identities/hashes.
    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred.",
                    "fields": [],
                }
            },
        )
