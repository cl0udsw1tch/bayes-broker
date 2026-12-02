from bayes_broker.errors import InvalidRequestError


class UnknownAlgorithmError(InvalidRequestError):
    pass


class InvalidParametersError(InvalidRequestError):
    pass
