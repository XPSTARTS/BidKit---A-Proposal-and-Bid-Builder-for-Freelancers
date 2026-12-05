from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class BidKitException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "BAD_REQUEST",
        details: dict[str, Any] | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(message)


class AuthenticationError(BidKitException):
    def __init__(
        self,
        message: str = "Authentication required.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", details)


class PermissionDeniedError(BidKitException):
    def __init__(
        self,
        message: str = "Permission denied.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, status.HTTP_403_FORBIDDEN, "FORBIDDEN", details)


class NotFoundError(BidKitException):
    def __init__(
        self,
        message: str = "Resource not found.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, status.HTTP_404_NOT_FOUND, "NOT_FOUND", details)


class ValidationError(BidKitException):
    def __init__(
        self,
        message: str = "Validation failed.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message, status.HTTP_422_UNPROCESSABLE_CONTENT, "VALIDATION_ERROR", details
        )


class ConflictError(BidKitException):
    def __init__(
        self,
        message: str = "Resource state conflict.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, status.HTTP_409_CONFLICT, "CONFLICT", details)


class QuotaExceededError(BidKitException):
    def __init__(
        self,
        message: str = "Hourly AI generation limit reached.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message, status.HTTP_429_TOO_MANY_REQUESTS, "RATE_LIMIT_EXCEEDED", details
        )


RateLimitError = QuotaExceededError


class AIServiceError(BidKitException):
    def __init__(
        self,
        message: str = "AI service temporarily unavailable.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, status.HTTP_502_BAD_GATEWAY, "AI_PROVIDER_ERROR", details)


AIProviderError = AIServiceError


class ExportError(BidKitException):
    def __init__(
        self,
        message: str = "Failed to export document PDF.",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message, status.HTTP_500_INTERNAL_SERVER_ERROR, "PDF_EXPORT_ERROR", details
        )


PdfExportError = ExportError


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(BidKitException)
    async def handle_bidkit_exception(_: Request, exc: BidKitException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )