class DomainError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class NotFoundError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, 404)


class ForbiddenError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, 403)


class ConflictError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, 409)