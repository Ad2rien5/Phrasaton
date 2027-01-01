class ConnectionHandlerError(Exception):
    """Exception raised the class ConnectionHandler"""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
