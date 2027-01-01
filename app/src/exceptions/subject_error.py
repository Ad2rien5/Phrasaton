class SubjectError(Exception):
    """Exception raised the class Subject"""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
