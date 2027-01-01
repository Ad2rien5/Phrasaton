import os
from pathlib import Path

import numpy as np
import polars as pl
import yaml
from scipy.sparse import csr_matrix

from app.src.exceptions.configuration_error import ConfigurationError
from app.src.exceptions.connection_handler_error import ConnectionHandlerError
from app.src.tools import path_algo


class ConnectionHandler:
    _instance = None
    _db_path = None
    _path_algo = None
    _connection_df = None
    _matrix = None  # matrix for path finding
    higher_df_usage = False  # if the df is used by another process
    weight_updated = False  # is the weight updated?

    def __new__(cls):
        """
        Singleton class constructor
        Initialisation with a configuration file
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            config_path = os.path.join("app", "config", "phrasaton_config.yaml")

            with open(config_path, "r") as file:
                config = yaml.safe_load(file)

            cls._instance._db_path = Path(
                config["database"]["connections_db"]["file_path"]
            )
            cls._instance._db_path.parent.mkdir(parents=True, exist_ok=True)

            if config["phrasaton"]["algorithm"] not in ["classic", "quick"]:
                raise ConfigurationError(
                    "The algorithm must be either 'classic' or 'quick'."
                )
            cls._instance._path_algo = config["phrasaton"]["algorithm"]

        return cls._instance

    def _set_df(self) -> None:
        """
        Initialise the df attribute
        This limit memory use by removing unnecessary memory usage
        """
        self._matrix = None

        if self._connection_df:
            return
        self._connection_df = pl.read_parquet(self._db_path)

    def _unset_df(self, update=False) -> None:
        """
        Unset the df attribute for memory purposes

        :param update:
        If true, update the parquet file with the current df
        """
        if not self.higher_df_usage:
            if update:
                self._connection_df.to_parquet(self._db_path)
            self._connection_df = None

    def init_db(self, connections: list[list[int]]) -> None:
        """
        Initialize the database
        :param connections:
        List of lists of connections to initialize the database with
        """
        if self._connection_df:
            raise ConnectionHandlerError("DB Connections already initialized")
        if self._db_path.exists():
            raise ConnectionHandlerError("DB already exists")

        schema = {
            "id_word1": pl.Int64,
            "id_word2": pl.Int64,
        }

        (
            pl.DataFrame(connections, schema=schema)
            .with_columns(pl.lit(1).alias("nb_occurrence"))
            .with_columns(pl.lit(0.0).alias("weight"))
            .to_parquet(self._db_path)
        )

    def add(self, connection: list[int]) -> None:
        """
        Add a connection to the database
        :param connection:
        connection to add (two int representing words ids)
        """
        self._set_df()
        pattern = (
            (pl.col("id_word1") == connection[0]) & (pl.col("id_word2") == connection[1])
        )

        if self._connection_df.filter(pattern).is_empty():
            self._connection_df = pl.concat([
                self._connection_df,
                pl.DataFrame(
                    {
                        "id_word1": connection[0],
                        "id_word2": connection[1],
                        "nb_occurrence": 1,
                        "weight": 1.0,
                    }
                )
            ])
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
        """
        Return the number of occurrences of one word or of a precise connection
        :param id1:
        ID of the word to look for
        :param id2:
        Second ID of the connection to look for (optional)
        :return:
        Number of occurrences
        """
        self._set_df()

        if id2 is None:
            result = (
                self._connection_df.select(
                    nb=pl.when(pl.col("id_word1") == id1)
                    .then(pl.col("nb_occurrence"))
                    .otherwise(0)
                )
                .sum()
                .item()
            )
        else:
            result = (
                self._connection_df.select(
                    nb=(
                        pl.when((pl.col("id_word1") == id1) & (pl.col("id_word2") == id2))
                        .then(pl.col("nb_occurrence"))
                        .otherwise(0)
                    )
                )
                .sum()
                .item()
            )
        self._unset_df()
        return result

    def remove_by_word(self, idw: int) -> int:
        """
        Remove a word from the database
        :param idw:
        ID of the word to delete
        :return:
        Amount of entry deleted
        """
        self._set_df()

        pattern = (pl.col("id_word1") != idw) & (pl.col("id_word2") != idw)
        nb_occurrence = (
            self._connection_df.filter(~pattern)
            .height
        )
        self._connection_df = self._connection_df.filter(pattern)

        self._unset_df(False)
        return nb_occurrence

    def amplify(self, ids: list[int], amount: int = 1) -> None:
        """
        Amplify connection related to a word
        Can help if you want to configure the chatbot to only speak about specifics topics
        :param ids:
        List of words to amplify
        :param amount:
        Amount to amplify with
        """
        self._set_df()

        pattern = pl.col("id_word1").is_in(ids) & pl.col("id_word2").is_in(ids)
        self._connection_df = self._connection_df.with_columns(
            pl.when(pattern)
            .then(pl.col("nb_occurrence") + amount)
            .otherwise(pl.col("nb_occurrence"))
            .alias("nb_occurrence")
        )
        self.weight_updated = False

        self._unset_df(True)

    def get_path(self, start: int, end: int) -> list[str]:
        """
        Find a path between two words

        :param start:
        Word to start with
        :param end:
        Word to end with
        :return:
        List of words that form a path
        """
        if not self._matrix:

            self._set_df()

            if not self.weight_updated:
                self._connection_df = self._connection_df.with_columns(
                    pl.then(1 / pl.col("nb_occurrence")).alias("weight")
                )
                self.weight_updated = True

            rows = self._connection_df["id_word1"].to_numpy()
            cols = self._connection_df["id_word2"].to_numpy()
            weights = self._connection_df["weight"].to_numpy()
            
            size = set(self._connection_df["id_word1"].unique().to_list())
            size.update(set(self._connection_df["id_word2"].unique().to_list()))
            size = len(size)

            self._unset_df()

            if np.any(weights < 0):
                raise ConnectionHandlerError("Weight can't be negative or null")

            self._matrix = csr_matrix(
                (
                    weights.astype(np.float32),
                    (rows.astype(np.int32), cols.astype(np.int32)),
                ),
                shape=(size, size),
                dtype=np.float32,
            )

        if self._path_algo == "quick":
            return path_algo.quick_dijkstra(self._matrix, start, end)
        return path_algo.classic_dijkstra(self._matrix, start, end)
