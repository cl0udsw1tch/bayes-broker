from bayes_broker.errors import AppError, ConflictError, NotFoundError


class PaperNotFoundError(NotFoundError):
    pass


class PaperNotArchivedError(NotFoundError):
    pass


class PaperAlreadyExistsError(ConflictError):
    pass


class PaperFetchError(AppError):
    """A paper's PDF couldn't be downloaded."""
