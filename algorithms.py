import heapq
import math
from itertools import count


def parcel_key(parcel):
    """Higher priority first; earlier deadline breaks ties."""
    return (-parcel["priority"], parcel["deadline"])


def merge_sort(parcels):
    """Return a new, stably sorted parcel list."""
    if len(parcels) <= 1:
        return parcels[:]

    middle = len(parcels) // 2
    left = merge_sort(parcels[:middle])
    right = merge_sort(parcels[middle:])

    result = []
    i = j = 0

    while i < len(left) and j < len(right):
        if parcel_key(left[i]) <= parcel_key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    result.extend(left[i:])
    result.extend(right[j:])
    return result


def knapsack(parcels, capacity):
    """Maximize total priority under an integer weight capacity."""
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        parcel = parcels[i - 1]
        weight = parcel["weight"]
        value = parcel["priority"]

        for available in range(capacity + 1):
            skip = dp[i - 1][available]
            dp[i][available] = skip

            if weight <= available:
                take = value + dp[i - 1][available - weight]
                dp[i][available] = max(skip, take)

    selected = []
    available = capacity

    for i in range(n, 0, -1):
        if dp[i][available] != dp[i - 1][available]:
            parcel = parcels[i - 1]
            selected.append(parcel)
            available -= parcel["weight"]

    selected.reverse()
    return selected, dp[n][capacity], dp


def dijkstra(graph, source):
    """Return distances and predecessor links from one source."""
    distance = {node: math.inf for node in graph}
    parent = {node: None for node in graph}
    distance[source] = 0

    serial = count()
    heap = [(0, next(serial), source)]

    while heap:
        current_distance, _, node = heapq.heappop(heap)

        if current_distance != distance[node]:
            continue

        for neighbor, edge_weight in graph[node].items():
            candidate = current_distance + edge_weight

            if candidate < distance[neighbor]:
                distance[neighbor] = candidate
                parent[neighbor] = node
                heapq.heappush(
                    heap,
                    (candidate, next(serial), neighbor)
                )

    return distance, parent


def reconstruct_path(parent, source, target):
    """Recover a path from Dijkstra's predecessor links."""
    path = []
    node = target

    while node is not None:
        path.append(node)

        if node == source:
            return path[::-1]

        node = parent[node]

    raise ValueError(f"No path from {source} to {target}")


def nearest_neighbor(depot, destinations, distances):
    """Construct a closed delivery tour using shortest distances."""
    unvisited = set(destinations)
    unvisited.discard(depot)

    route = [depot]
    current = depot
    total_distance = 0

    while unvisited:
        next_stop = min(
            unvisited,
            key=lambda node: (distances[current][node], node)
        )

        leg_distance = distances[current][next_stop]

        if math.isinf(leg_distance):
            raise ValueError(
                f"Unreachable delivery stop: {next_stop}"
            )

        route.append(next_stop)
        total_distance += leg_distance
        unvisited.remove(next_stop)
        current = next_stop

    if len(route) > 1:
        return_distance = distances[current][depot]

        if math.isinf(return_distance):
            raise ValueError("Cannot return to depot")

        total_distance += return_distance
        route.append(depot)

    return route, total_distance