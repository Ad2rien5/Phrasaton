import os
import yaml
import polars as pl

from pathlib import Path

from app.src.exceptions.connection_handler_error import ConnectionHandlerError
from app.src.tools.dijkstra import dijkstra


class ConnectionHandler:
    _instance = None
    _db_path = None
    _connection_df = None
    higher_df_usage = False # if the df is used by another process
    weight_updated = False # is the weight updated?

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

    def _unset_df(self, update= False) -> None:
        if not self.higher_df_usage:
            if update:
                self._connection_df.to_parquet(self._db_path)
            self._connection_df = None

    def init_db(self, connections: list[list[int]]) -> None:

        if self._connection_df :
            raise ConnectionHandlerError("DB Connections already initialized")
        if self._db_path.exists():
            raise ConnectionHandlerError("DB already exists")

        schema = {
            "id_word1": pl.Int64,
            "id_word2": pl.Int64,
        }

        (
            pl
            .DataFrame(connections, schema=schema)
            .with_columns(pl.lit(1).alias("nb_occurrence"))
            .with_columns(pl.lit(0.0).alias("weight"))
            .to_parquet(self._db_path)
        )

    def add(self, connection: list[int]) -> None:
        self._set_df()
        pattern = pl.col("id_word1") == connection[0] & pl.col("id_word2") == connection[1]

        if self._connection_df.filter(pattern).is_empty():
            self._connection_df = pl.concat(
                pl.DataFrame({
                    "id_word1": connection[0],
                    "id_word2": connection[1],
                    "nb_occurrence": 1,
                    "weight": 1.0,
                })
            )
        else:
            self._connection_df = self._connection_df.with_columns(
                pl.when(pattern)
                .then(pl.col("nb_occurrence") + 1)
                .otherwise(pl.col("nb_occurrence"))
                .alias("nb_occurrence")
            )
            self.weight_updated = False

        self._unset_df(True)


    def get_total_occ(self, id1: int, id2: int = None) -> int:
        self._set_df()

        if id2 is None:
            result = self._connection_df.select(
                nb=pl.when(pl.col("id_word1") == id1).then(pl.col("nb_occurrence")).otherwise(0)
            ).sum().item()
        else:
            result = self._connection_df.select(
                nb=(
                    pl.when(pl.col("id_word1") == id1 & pl.col("id_word2") == id2)
                    .then(pl.col("nb_occurrence"))
                    .otherwise(0)
                )
            ).sum().item()
        self._unset_df()
        return result

    def remove_by_word(self, idw: int) -> int:
        self._set_df()

        pattern = pl.col("id_word1") != idw & pl.col("id_word2") != idw
        anti_patern = pl.col("id_word1") != idw & pl.col("id_word2") != idw
        nb_occurrence = (
            self._connection_df
            .filter(anti_patern)
            .select(pl.col("id_word1"))
            .count()
            .item()
        )
        self._connection_df = self._connection_df.filter(pattern)

        self._unset_df(False)
        return nb_occurrence


    def amplify(self, ids: list[int], amount: int = 1) -> None:
        self._set_df()

        pattern = pl.col("id_word1").is_in(ids) & pl.col("id_word2").is_in(ids)
        self._connection_df = self._connection_df.with_columns(
            pl.when(pattern)
            .then(pl.col("nb_occurrence") + amount)
            .otherwise(pl.col("nb_occurrence"))
            .alias("nb_occurrence")
        )
        self.weight_updated = False

        self._unset_df(False)

    def get_path(self, start: int, end: int) -> list[str]:
        self._set_df()

        if not self.weight_updated:
            self._connection_df = self._connection_df.with_columns(
                pl.then(1 / pl.col("nb_occurrence"))
                .alias("weight")
            )
            self.weight_updated = True

        graph = {}

        edges = self._connection_df.select(
            ["objet1", "objet2", "weight"]
        ).iter_rows()

        for objet1, objet2, weight in edges:

            # Init nods
            if objet1 not in graph:
                graph[objet1] = {}

            if objet2 not in graph:
                graph[objet2] = {}

            # add connection
            graph[objet1][objet2] = weight

        del edges
        self._unset_df()

        result = dijkstra(graph, start, end)
        return result
