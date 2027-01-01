class ConfigurationError(Exception):
    """Exception raised in case of error in the phrasaton_config.yaml"""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
