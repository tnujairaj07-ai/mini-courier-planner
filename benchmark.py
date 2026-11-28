import csv
import random
import statistics
from pathlib import Path

import matplotlib.pyplot as plt

from main import plan


def generate_dataset(n, vertices, capacity, seed):
    rng = random.Random(seed)
    nodes = [f"N{i}" for i in range(vertices)]
    graph = {node: {} for node in nodes}

    def add_edge(u, v, weight):
        graph[u][v] = weight
        graph[v][u] = weight

    # A chain guarantees a connected graph.
    for i in range(vertices - 1):
        add_edge(
            nodes[i],
            nodes[i + 1],
            rng.randint(1, 20)
        )

    # Add extra roads while retaining a sparse graph.
    for _ in range(2 * vertices):
        u, v = rng.sample(nodes, 2)
        if v not in graph[u]:
            add_edge(u, v, rng.randint(1, 20))

    parcels = [
        {
            "id": f"P{i}",
            "destination": rng.choice(nodes[1:]),
            "weight": rng.randint(1, 10),
            "priority": rng.randint(1, 100),
            "deadline": rng.randint(1, 30),
        }
        for i in range(n)
    ]

    return {
        "capacity": capacity,
        "depot": nodes[0],
        "parcels": parcels,
        "graph": graph,
    }


def main():
    output = Path("results")
    output.mkdir(exist_ok=True)

    cases = [
        (20, 10, 30),
        (50, 20, 60),
        (100, 35, 100),
        (250, 60, 150),
        (500, 100, 200),
    ]

    rows = []

    for n, vertices, capacity in cases:
        data = generate_dataset(
            n, vertices, capacity, seed=n
        )

        plan(data)  # Warm-up, excluded from recorded samples.
        runs = [plan(data) for _ in range(7)]

        row = {
            "parcels": n,
            "vertices": vertices,
            "edges": sum(
                len(neighbors)
                for neighbors in data["graph"].values()
            ) // 2,
            "capacity": capacity,
            "selected_stops": len({
                p["destination"]
                for p in runs[0]["selected"]
            }),
        }

        for metric in runs[0]["timings"]:
            row[metric] = statistics.median(
                run["timings"][metric] for run in runs
            )

        rows.append(row)

    with (output / "runtime.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    metrics = list(runs[0]["timings"])
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))

    for axis, metric in zip(axes.flat, metrics):
        axis.plot(
            [row["parcels"] for row in rows],
            [row[metric] for row in rows],
            marker="o"
        )
        axis.set_title(metric.replace("_", " "))
        axis.set_xlabel("Parcel count")
        axis.set_ylabel("Median runtime (ms)")
        axis.grid(alpha=0.3)

    fig.suptitle(
        "End-to-end workload scaling: graph size and capacity also vary"
    )
    fig.tight_layout()
    fig.savefig(
        output / "runtime_chart.png", dpi=200
    )
    plt.close(fig)


if __name__ == "__main__":
    main()