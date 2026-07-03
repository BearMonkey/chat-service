
class BusinessException(Exception):
    code: int

    
    def __init__(self, code: int = 400, message: str = ""):
        super().__init__(message)
        self.code = code
