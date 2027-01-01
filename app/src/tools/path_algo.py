import heapq
import numpy as np

from scipy.sparse.csgraph import dijkstra
from app.src.exceptions.path_algo_error import PathAlgoError


def quick_dijkstra(matrix, start: int, end: int) -> (list[int], float):
    """
    Dijkstra's algorithm for finding the shortest paths using scipy function

    :param matrix:
    Scipy sparse matrix containing all available paths
    :param start:
    Word to start with
    :param end:
    Word to end with
    :return:
    List of words that form a path and the total weight of the path
    """
    distances, predecessors = dijkstra(
        matrix,
        directed=True,
        indices=start,
        return_predecessors=True
    )

    distance = distances[end]

    if not np.isfinite(distance):
        raise PathAlgoError("No path found")

    path = []
    current = end

    while current != start:
        path.append(current)
        current = predecessors[current]

        if current < 0:
            raise PathAlgoError("No path found")

    path.append(start)
    path.reverse()

    return path, distance


def classic_dijkstra(matrix, start: int, end: int) -> (list[int], float):
    """
    Dijkstra's algorithm for finding the shortest paths using python and binary pile

    :param matrix:
    Scipy sparse matrix containing all available paths
    :param start:
    Word to start with
    :param end:
    Word to end with
    :return:
    List of words that form a path and the total weight of the path
    """
    copy_matrix = matrix

    distances = np.full(copy_matrix.size, np.inf, dtype=np.float64)
    distances[start] = 0.0
    previous = np.full(copy_matrix.size, -1, dtype=np.int32)

    queue = [(0, start)]

    while queue:

        current_dist, current = heapq.heappop(queue)

        # Ignore useless entry
        if current_dist > distances[current]:
            continue

        # Destination achieved
        if current == end:
            break

        # Get neighbors in CSR
        start_pos = copy_matrix.indptr[current]
        end_pos = copy_matrix.indptr[current + 1]

        for pos in range(start_pos, end_pos):

            neighbor = copy_matrix.indices[pos]
            weight = copy_matrix.data[pos]

            new_dist = current_dist + weight

            # Update the best path
            if new_dist < distances[neighbor]:
                distances[neighbor] = new_dist
                previous[neighbor] = current

                heapq.heappush(
                    queue,
                    (new_dist, neighbor)
                )

    if not np.isfinite(distances[end]):
        raise PathAlgoError("No path found")

    path = []
    current = end

    while current != start:
        path.append(current)
        current = previous[current]

        if current < 0:
            return None, float("inf")

    path.append(start)
    path.reverse()

    return path, distances[end]
