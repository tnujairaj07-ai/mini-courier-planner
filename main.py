import argparse
import json
import math
from time import perf_counter

from algorithms import (
    merge_sort,
    knapsack,
    dijkstra,
    reconstruct_path,
    nearest_neighbor,
)


def validate(data):
    capacity = data["capacity"]
    depot = data["depot"]
    graph = data["graph"]
    parcels = data["parcels"]

    if type(capacity) is not int or capacity < 0:
        raise ValueError("Capacity must be a nonnegative integer")

    if not isinstance(graph, dict) or not graph:
        raise ValueError("Graph must be a nonempty dictionary")

    if not all(isinstance(node, str) for node in graph):
        raise ValueError("Graph node names must be strings")

    if depot not in graph:
        raise ValueError("Depot must exist in the graph")

    for source, neighbors in graph.items():
        if not isinstance(neighbors, dict):
            raise ValueError("Each adjacency list must be a dictionary")

        for target, weight in neighbors.items():
            if target not in graph:
                raise ValueError(f"Unknown graph node: {target}")

            if (
                type(weight) not in (int, float)
                or not math.isfinite(weight)
                or weight < 0
            ):
                raise ValueError(
                    "Road weights must be finite and nonnegative"
                )

            if graph[target].get(source) != weight:
                raise ValueError(
                    "Undirected roads must have matching reverse edges"
                )

    if not isinstance(parcels, list):
        raise ValueError("Parcels must be a list")

    seen = set()

    for parcel in parcels:
        parcel_id = parcel["id"]

        if not isinstance(parcel_id, str) or parcel_id in seen:
            raise ValueError("Parcel IDs must be unique strings")

        seen.add(parcel_id)

        if parcel["destination"] not in graph:
            raise ValueError("Parcel destination is not in graph")

        if type(parcel["weight"]) is not int or parcel["weight"] <= 0:
            raise ValueError("Parcel weights must be positive integers")

        if (
            type(parcel["priority"]) is not int
            or parcel["priority"] < 0
        ):
            raise ValueError("Priorities must be nonnegative integers")

        if (
            type(parcel["deadline"]) is not int
            or parcel["deadline"] < 0
        ):
            raise ValueError("Deadlines must be nonnegative integers")


def plan(data):
    validate(data)

    graph = data["graph"]
    depot = data["depot"]
    capacity = data["capacity"]
    timings = {}

    start = perf_counter()
    depot_distances, depot_parents = dijkstra(graph, depot)
    timings["depot_dijkstra_ms"] = (
        perf_counter() - start
    ) * 1000

    rejected = [
        p for p in data["parcels"]
        if math.isinf(depot_distances[p["destination"]])
    ]

    eligible = [
        p for p in data["parcels"]
        if not math.isinf(depot_distances[p["destination"]])
    ]

    start = perf_counter()
    ordered = merge_sort(eligible)
    timings["sorting_ms"] = (perf_counter() - start) * 1000

    start = perf_counter()
    selected, score, dp = knapsack(ordered, capacity)
    timings["knapsack_ms"] = (perf_counter() - start) * 1000

    destinations = {p["destination"] for p in selected}

    distances = {depot: depot_distances}
    parents = {depot: depot_parents}

    start = perf_counter()

    for source in sorted(destinations - {depot}):
        distances[source], parents[source] = dijkstra(
            graph, source
        )

    timings["selected_sources_dijkstra_ms"] = (
        perf_counter() - start
    ) * 1000

    start = perf_counter()
    route, total_distance = nearest_neighbor(
        depot, destinations, distances
    )
    timings["nearest_neighbor_ms"] = (
        perf_counter() - start
    ) * 1000

    start = perf_counter()
    road_route = [depot]
    legs = []

    for source, target in zip(route, route[1:]):
        path = reconstruct_path(
            parents[source], source, target
        )
        legs.append({
            "source": source,
            "target": target,
            "distance": distances[source][target],
            "path": path,
        })
        road_route.extend(path[1:])

    timings["path_expansion_ms"] = (
        perf_counter() - start
    ) * 1000

    return {
        "ordered": ordered,
        "selected": selected,
        "score": score,
        "weight": sum(p["weight"] for p in selected),
        "rejected": rejected,
        "route": route,
        "road_route": road_route,
        "distance": total_distance,
        "legs": legs,
        "depot_distances": depot_distances,
        "timings": timings,
        "dp": dp,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Mini-Courier Planner"
    )
    parser.add_argument("dataset")
    parser.add_argument("--show-dp", action="store_true")
    args = parser.parse_args()

    with open(args.dataset, encoding="utf-8") as file:
        data = json.load(file)

    result = plan(data)

    print("\nSORTED ELIGIBLE PARCELS")
    for parcel in result["ordered"]:
        print(parcel)

    print("\nPACKING PLAN")
    print("Selected:", [p["id"] for p in result["selected"]])
    print("Total weight:", result["weight"])
    print("Capacity:", data["capacity"])
    print("Total priority:", result["score"])

    selected_ids = {p["id"] for p in result["selected"]}
    print(
        "Eligible but not selected:",
        [
            p["id"] for p in result["ordered"]
            if p["id"] not in selected_ids
        ]
    )

    print(
        "Excluded as unreachable:",
        [p["id"] for p in result["rejected"]]
    )

    print("\nSHORTEST DISTANCES FROM DEPOT")
    for node in sorted(result["depot_distances"]):
        print(node, result["depot_distances"][node])

    print("\nDELIVERY TOUR")
    print(" -> ".join(result["route"]))

    print("\nACTUAL ROAD ROUTE")
    print(" -> ".join(result["road_route"]))
    print("Total distance:", result["distance"], "km")

    print("\nROUTE LEGS")
    for leg in result["legs"]:
        print(
            f"{leg['source']} -> {leg['target']}: "
            f"{leg['distance']} km via "
            + " -> ".join(leg["path"])
        )

    print("\nALGORITHM RUNTIMES")
    for name, milliseconds in result["timings"].items():
        print(f"{name}: {milliseconds:.6f} ms")

    if args.show_dp:
        print("\nDP TABLE")
        for row in result["dp"]:
            print(row)


if __name__ == "__main__":
    main()