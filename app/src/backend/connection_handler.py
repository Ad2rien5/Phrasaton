import os
import yaml

from pathlib import Path

import polars as pl


class ConnectionHandler:
    _instance = None
    _db_path = None
    _connection_df = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            config_path = os.path.join('app', 'config', 'phrasaton_config.yaml')
            
            with open(config_path, 'r') as file:
                config = yaml.safe_load(file)
            
            cls._instance._db_path = Path(config['database']['connections_db']['file_path'])
            cls._instance._db_path.parent.mkdir(parents=True, exist_ok=True)
            
        return cls._instance

    def _set_df(self) -> None:
        if self._connection_df:
            return
        self._connection_df = pl.read_parquet(self._db_path)

    def add(self, connection: list[str]) -> None:
        pass

    def init_db(self, connections: list[list[str]]) -> None:
        pass

    def get_total_occ(self, id1: int, id2: int = None) -> int:
        pass

    def remove_by_word(self, idw: int) -> int:
        pass

    def amplify(self, ids: list[int]) -> None:
        pass

    def get_path(self, start: int, end: int) -> list[str]:
        pass