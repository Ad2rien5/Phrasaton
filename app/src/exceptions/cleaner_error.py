class CleanerError(Exception):
    """Exception raised the class Cleaner"""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
