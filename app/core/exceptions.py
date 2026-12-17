class AppException(Exception):
    status_code: int = 400

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)

#Ressource introuvable (404)

class NotFoundException(AppException):
    status_code = 404

#une valeur déjà utilisée
class ConflictException(AppException):
    status_code = 409

# Règle métier non respectée
class BusinessRuleException(AppException):
    status_code = 400