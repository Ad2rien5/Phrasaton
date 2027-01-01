import numpy as np
import pytest
from scipy.sparse import csr_matrix

from app.src.exceptions.path_algo_error import PathAlgoError
from app.src.tools.path_algo import quick_dijkstra, classic_dijkstra


@pytest.fixture
def graph():
    """
    directed graph

        0 --2.0--> 1 --1.0--> 2
        |                     |
        5.0                  2.5
        |                     |
        v                     v
        3 --1.0-------------->4
    """
    return csr_matrix(
        (
            np.array([
                2.0, 5.0,
                1.0,
                2.5,
                1.0
            ], dtype=np.float64),
            (
                [0, 0, 1, 2, 3],
                [1, 3, 2, 4, 4]
            )
        ),
        shape=(5, 5)
    )


@pytest.fixture
def disconnected_graph():
    """
    Unconnected graph
    """
    return csr_matrix(
        (
            np.array([1.0, 2.0], dtype=np.float64),
            (
                [0, 2],
                [1, 3]
            )
        ),
        shape=(4, 4)
    )


@pytest.fixture
def algorithms():
    return [
        quick_dijkstra,
        classic_dijkstra
    ]


@pytest.mark.parametrize(
    "start, end, expected_path, expected_distance",
    [
        (0, 4, [0, 1, 2, 4], 5.5),
        (0, 1, [0, 1], 2.0),
        (0, 3, [0, 3], 5.0),
        (1, 4, [1, 2, 4], 3.5),
        (2, 4, [2, 4], 2.5),
    ]
)
def test_shortest_path(
        graph,
        algorithms,
        start,
        end,
        expected_path,
        expected_distance
):
    for algorithm in algorithms:
        path, distance = algorithm(graph, start, end)

        assert path == expected_path, f"algo: {algorithm}, \npath: {path}, \nexpected: {expected_path}"
        assert distance == pytest.approx(expected_distance), f"algo: {algorithm}, \npath: {path}, \nexpected: {expected_path}"


def test_same_start_and_end(graph, algorithms):
    """
    Same start and end check
    """
    for algorithm in algorithms:
        path, distance = algorithm(graph, 2, 2)

        assert path == [2], f"algo: {algorithm}, \npath: {path}"
        assert distance == pytest.approx(0.0), f"algo: {algorithm}, \npath: {path}"


def test_no_path(disconnected_graph, algorithms):
    """
    No possible path check
    """
    for algorithm in algorithms:
        with pytest.raises(PathAlgoError, match="No path found"):
            algorithm(disconnected_graph, 0, 3)


def test_directed_graph(algorithms):
    """
    Oriented graph check
    """
    graph = csr_matrix(
        (
            np.array([3.0], dtype=np.float64),
            (
                [0],
                [1]
            )
        ),
        shape=(2, 2)
    )

    for algorithm in algorithms:
        path, distance = algorithm(graph, 0, 1)

        assert path == [0, 1], f"algo: {algorithm}, \npath: {path}, \nexpected: {[0, 1]}"
        assert distance == pytest.approx(3.0), f"algo: {algorithm}, \ndistance: {distance}, \nexpected: {pytest.approx(3.0)}"

        with pytest.raises(PathAlgoError, match="No path found"):
            algorithm(graph, 1, 0)


def test_float_weights(algorithms):
    """
    Floating weight check
    """
    graph = csr_matrix(
        (
            np.array([0.1, 0.2, 0.15], dtype=np.float64),
            (
                [0, 1, 0],
                [1, 2, 2]
            )
        ),
        shape=(3, 3)
    )

    for algorithm in algorithms:
        path, distance = algorithm(graph, 0, 2)

        assert path == [0, 1, 2], f"algo: {algorithm}, \npath: {path}, \nexpected: {[0, 1, 2]}"
        assert distance == pytest.approx(0.3), f"algo: {algorithm}, \ndistance: {distance}, \nexpected: {pytest.approx(3.0)}"


def test_choose_shortest_among_multiple_paths(algorithms):
    """
    Best weight path check

    0 -> 1 -> 3 = 10
    0 -> 2 -> 3 = 5
    """
    graph = csr_matrix(
        (
            np.array([
                2.0, 1.0,
                3.0, 2.0
            ], dtype=np.float64),
            (
                [0, 0, 1, 2],
                [1, 2, 3, 3]
            )
        ),
        shape=(4, 4)
    )

    for algorithm in algorithms:
        path, distance = algorithm(graph, 0, 3)

        assert path == [0, 2, 3], f"algo: {algorithm}, \npath: {path}, \nexpected: {[0, 2, 3]}"
        assert distance == pytest.approx(5.0), f"algo: {algorithm}, \ndistance: {distance}, \nexpected: {pytest.approx(5.0)}"


def test_revisit_node_with_better_distance(algorithms):
    """
    Prevent revisit check

    0 -> 1 -> 2 = 10
    0 -> 2 = 2
    """
    graph = csr_matrix(
        (
            np.array([8.0, 2.0, 1.0], dtype=np.float64),
            (
                [0, 0, 2],
                [1, 2, 1]
            )
        ),
        shape=(3, 3)
    )

    for algorithm in algorithms:
        path, distance = algorithm(graph, 0, 1)

        assert path == [0, 2, 1], f"algo: {algorithm}, \npath: {path}, \nexpected: {[0, 2, 1]}"
        assert distance == pytest.approx(3.0), f"algo: {algorithm}, \ndistance: {distance}, \nexpected: {pytest.approx(3.0)}"


def test_graph_with_zero_weight(algorithms):
    """
    Zero weight check
    """
    graph = csr_matrix(
        (
            np.array([0.0, 2.0, 5.0], dtype=np.float64),
            (
                [0, 1, 0],
                [1, 2, 2]
            )
        ),
        shape=(3, 3)
    )

    for algorithm in algorithms:
        path, distance = algorithm(graph, 0, 2)

        assert path == [0, 1, 2], f"algo: {algorithm}, \npath: {path}, \nexpected: {[0, 2, 1]}"
        assert distance == pytest.approx(2.0), f"algo: {algorithm}, \ndistance: {distance}, \nexpected: {pytest.approx(2.0)}"
