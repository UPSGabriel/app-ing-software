class SGMError(Exception):
    """Base exception for expected business errors."""


class ResourceNotFoundError(SGMError):
    pass


class BusinessRuleError(SGMError):
    pass


class PermissionDeniedError(SGMError):
    pass
