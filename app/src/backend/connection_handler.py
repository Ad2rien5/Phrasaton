import os
import yaml

from pathlib import Path

class ConnectionHandler:
    _instance = None
    _db_path = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            config_path = os.path.join('app', 'config', 'phrasaton_config.yaml')
            
            with open(config_path, 'r') as file:
                config = yaml.safe_load(file)
            
            cls._instance._db_path = Path(config['database']['connections_db']['file_path'])
            cls._instance._db_path.parent.mkdir(parents=True, exist_ok=True)

            with cls._instance._db_path.open("a", encoding="utf-8"):
                pass

        return cls._instance