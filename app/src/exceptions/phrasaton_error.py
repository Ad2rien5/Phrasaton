class PhrasatonError(Exception):
    """Exception raised the class Phrasaton"""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
