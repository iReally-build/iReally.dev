class ServiceError(Exception):
    """A problem the caller can explain to a person (bad input, not a bug).

    The CLI prints the message; later the API will turn these into 4xx responses.
    """


class NotFoundError(ServiceError):
    pass


class ConflictError(ServiceError):
    pass


class BadRequestError(ServiceError):
    pass


class UnauthorizedError(ServiceError):
    """Not signed in, or the token is invalid or expired."""


class ForbiddenError(ServiceError):
    """Signed in, but not allowed to do this."""
