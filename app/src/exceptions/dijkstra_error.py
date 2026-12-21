class DijkstraError(Exception):
    """Exception raised the class Dijkstra"""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)