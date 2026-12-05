from bayes_broker.errors import AppError, ConflictError, InvalidRequestError, NotFoundError


class PaperNotFoundError(NotFoundError):
    pass


class PaperNotArchivedError(NotFoundError):
    pass


class PaperAlreadyExistsError(ConflictError):
    pass


class PaperFetchError(AppError):
    """A paper's PDF couldn't be downloaded."""


class InvalidLibraryError(InvalidRequestError):
    """A library file or folder couldn't be read."""
