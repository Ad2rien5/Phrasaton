class WordHandlerError(Exception):
    """Exception raised the class WordHandler"""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
