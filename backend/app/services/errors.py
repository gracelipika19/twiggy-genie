class ServiceError(Exception):
    def __init__(self, code: str, message: str, status: int = 409):
        super().__init__(message)
        self.code = code
        self.status = status
        self.message = message


def missing(resource):
    return ServiceError("NOT_FOUND", f"{resource} not found", 404)
