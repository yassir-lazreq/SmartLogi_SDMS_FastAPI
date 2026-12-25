from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 400
    code = "APP_ERROR"

    def __init__(self, message: str, details: str | None = None):
        self.message = message
        self.details = details
        super().__init__(message)


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"

    def __init__(
        self, message: str = "Authentification requise ou token invalide."
    ) -> None:
        super().__init__(message)


class AuthError(UnauthorizedError):
    """Authentication failure returned with an HTTP 401 response."""


class BusinessRuleError(AppError):
    status_code = 422
    code = "BUSINESS_RULE_ERROR"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"

    def __init__(
        self,
        message: str = "Vous n'avez pas les droits pour cette opération.",
    ) -> None:
        super().__init__(message)


class LLMError(AppError):
    status_code = 502
    code = "LLM_ERROR"


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message, "details": exc.details},
    )