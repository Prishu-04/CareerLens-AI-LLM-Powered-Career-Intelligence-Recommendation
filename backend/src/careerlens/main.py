"""FastAPI application factory and transport-level error handling."""

import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from careerlens.application.ports.copilot import CopilotError
from careerlens.application.ports.essay import DraftError
from careerlens.application.use_cases.check_readiness import CheckReadiness
from careerlens.config import Settings
from careerlens.domain.core import InvalidIdentity
from careerlens.domain.resume import ResumeError

logger = logging.getLogger("careerlens.http")
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def create_app(
    settings: Settings,
    check_readiness: CheckReadiness,
    health_router: APIRouter,
) -> FastAPI:
    docs_url = "/docs" if settings.app_env != "production" else None
    application = FastAPI(
        title="CareerLens API",
        version="1.0.0",
        docs_url=docs_url,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_url else None,
    )
    application.state.check_readiness = check_readiness
    application.include_router(health_router)

    @application.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        supplied_id = request.headers.get("x-request-id", "")
        request_id = supplied_id if REQUEST_ID_PATTERN.fullmatch(supplied_id) else str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        if request.url.path.startswith("/api/v1/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Referrer-Policy"] = "no-referrer"
        logger.info(
            "http_request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "status_code": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
        return response

    @application.exception_handler(CopilotError)
    async def chat_error(request: Request, exc: CopilotError) -> JSONResponse:
        return error_response(request, exc.status, exc.code, exc.code.replace("_", " "))

    @application.exception_handler(DraftError)
    async def draft_error(request: Request, exc: DraftError) -> JSONResponse:
        return error_response(request, exc.status, exc.code, exc.code.replace("_", " "))

    @application.exception_handler(ResumeError)
    async def resume_error(request: Request, exc: ResumeError) -> JSONResponse:
        message = {
            "textless_pdf_no_ocr": "No readable text. OCR is unavailable; paste text instead.",
            "encrypted_pdf": "Encrypted PDFs are unsupported.",
            "too_many_pages": "Use at most 20 pages.",
            "too_large": "Upload at most 5,000,000 bytes.",
            "too_much_text": "Use at most 200,000 characters.",
        }.get(exc.code, exc.code.replace("_", " "))
        return error_response(request, exc.status, exc.code, message)

    @application.exception_handler(InvalidIdentity)
    async def invalid(request: Request, exc: InvalidIdentity) -> JSONResponse:
        return error_response(request, 401, "invalid_identity", "Login rejected.")

    @application.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return error_response(
            request,
            exc.status_code,
            "http_error",
            "The request could not be completed.",
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        issues = [
            {"location": list(error.get("loc", ())), "type": error.get("type", "invalid")}
            for error in exc.errors()
        ]
        return error_response(
            request,
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "validation_error",
            "Request validation failed.",
            {"issues": issues},
        )

    @application.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unhandled_exception",
            extra={"request_id": getattr(request.state, "request_id", "unknown")},
        )
        return error_response(
            request,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "internal_error",
            "An unexpected error occurred.",
        )

    return application


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, object] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "code": code,
            "message": message,
            "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
            "details": details or {},
        },
    )
