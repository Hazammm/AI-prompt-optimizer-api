class AppError(Exception):
    status_code = 500
    code = "internal_error"
    message = "Something went wrong"

    def __init__(self, message: str | None = None, headers: dict[str, str] | None = None) -> None:
        self.message = message or self.message
        self.headers = headers
        super().__init__(self.message)


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"
    message = "Invalid or expired credentials"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message, headers={"WWW-Authenticate": "Bearer"})


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    message = "Resource not found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
    message = "Resource already exists"


class DailyLimitError(AppError):
    status_code = 429
    code = "daily_limit_reached"
    message = "Daily optimization limit reached"

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(headers={"Retry-After": str(retry_after_seconds)})


class AIResponseError(AppError):
    status_code = 502
    code = "ai_invalid_response"
    message = "The AI model returned an unusable response, please try again"


class AIUnavailableError(AppError):
    status_code = 503
    code = "ai_unavailable"
    message = "The AI model is currently unavailable"


class DatabaseUnavailableError(AppError):
    status_code = 503
    code = "database_unavailable"
    message = "The database is currently unavailable"
