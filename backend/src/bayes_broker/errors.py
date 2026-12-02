"""Expected, client-facing failures. The API layer maps each family to an HTTP status."""


class AppError(Exception):
    pass


class NotFoundError(AppError):
    pass


class ConflictError(AppError):
    pass


class InvalidRequestError(AppError):
    pass
