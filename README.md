# Mini-Courier Planner

**Course:** Design & Analysis of Algorithms (ETCCDA302)
**University:** K.R. Mangalam University, Gurugram, Haryana
**Faculty:** Dr. Shweta Agarwal
**Student:** Tanuj [add surname] | **Roll No.:** [fill in]

## Project Overview

Mini-Courier Planner is a Python prototype of a courier planning system. Given a list of parcels, a vehicle capacity and a road network, it:

1. Sorts the parcels by priority and deadline.
2. Chooses the best set of parcels for one delivery trip.
3. Finds shortest road paths between delivery points.
4. Builds an approximate delivery route that starts and ends at the depot.
5. Measures the runtime of each major step.

## Algorithms Used

| Task | Algorithm | Time complexity |
|---|---|---|
| Parcel sorting | Merge sort | O(n log n) |
| Parcel selection | 0/1 knapsack, dynamic programming | O(nC) |
| Shortest paths | Dijkstra with a min-heap | O((V + E) log V) |
| Delivery order | Nearest-neighbour TSP heuristic | O(k²) |

Where n is the number of eligible parcels, C is the vehicle capacity, V and E are the graph's vertices and edges, and k is the number of delivery stops.

## How It Works

1. Load the JSON dataset and validate it.
2. Run Dijkstra from the depot to find which destinations are reachable.
3. Merge-sort the reachable parcels (highest priority first, earlier deadline breaks ties).
4. Run the knapsack DP to pick the set with the highest total priority within the capacity.
5. Run Dijkstra from each selected stop to get stop-to-stop shortest distances.
6. Build the delivery tour with nearest neighbour, then return to the depot.
7. Expand each leg into the actual road path and print the results and timings.

## Project Structure

```text
mini-courier-planner/
├── main.py              # Entry point
├── algorithms.py        # Merge sort, knapsack, Dijkstra, nearest neighbour
├── planner.py           # Integrated pipeline with timing
├── benchmark.py         # Runtime experiments and chart
├── test_project.py      # Unit tests
├── requirements.txt
├── README.md
├── data/
│   └── sample.json
├── results/
│   ├── runtime.csv
│   ├── runtime_chart.png
│   └── sample_output.txt
├── screenshots/
└── report/
```

## Requirements

- Python 3.9 or later
- matplotlib (used only for the runtime chart)

## Installation

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
```

`requirements.txt` contains:

```text
matplotlib
```

## Dataset Format

Datasets are JSON files:

```json
{
  "capacity": 7,
  "depot": "O",
  "parcels": [
    {"id": "P1", "destination": "A", "weight": 2, "priority": 6, "deadline": 2}
  ],
  "graph": {
    "O": {"A": 4, "B": 2},
    "A": {"O": 4, "B": 1}
  }
}
```

- `capacity`: non-negative integer, the maximum total parcel weight.
- `depot`: starting and ending node, which must exist in the graph.
- `parcels`: unique `id`, a `destination` node, and integer `weight` (positive), `priority` and `deadline`.
- `graph`: adjacency list. Roads are undirected, so each road appears in both directions with the same non-negative distance (km).

## How to Run

Run the planner on the sample dataset, including the DP table:

```bash
python main.py data/sample.json --show-dp
```

Save the output to a file:

```bash
python main.py data/sample.json --show-dp > results/sample_output.txt
```

Run the tests:

```bash
python -m unittest -v
```

Run the benchmarks (creates `results/runtime.csv` and `results/runtime_chart.png`):

```bash
python benchmark.py
```

## Sample Result

For `data/sample.json` (capacity 7):

| Item | Result |
|---|---|
| Sorted parcels | P3, P2, P1, P4 |
| Selected parcels | P3, P1, P4 |
| Total weight | 7 of 7 |
| Total priority | 22 |
| Shortest distances from O | A = 3, B = 2, C = 8, D = 10 |
| Delivery tour | O → A → C → D → O |
| Road route | O → B → A → C → D → C → A → B → O |
| Total distance | 20 km |

Loading parcels in sorted order would give P3 + P2 with priority 21, so the DP result of 22 is better.

## Performance Testing

`benchmark.py` generates random connected datasets from 20 to 1,000 parcels. It records the median runtime of these steps:

- Depot Dijkstra
- Merge sort
- Knapsack DP
- Dijkstra from the selected stops
- Nearest neighbour

Results are in `results/runtime.csv` and `results/runtime_chart.png`. Timings depend on your machine. Run `benchmark.py` yourself and record your Python version, CPU and RAM in the report.

## Assumptions and Limitations

- One vehicle, one trip, one depot.
- Each parcel is either loaded fully or not at all.
- Packing is by weight only, with no volume or shape.
- Deadlines affect sorting only. On-time arrival is not guaranteed.
- Parcels whose destination is unreachable are excluded and reported.
- Road distances must be non-negative.
- Packing and routing are solved separately, not jointly.
- Nearest neighbour gives an approximate route, not the shortest possible tour.
- The knapsack DP is pseudo-polynomial, so a very large capacity needs more time and memory.

## Possible Improvements

- Use a 1-D knapsack array to reduce memory.
- Improve the route with 2-opt.
- Stop Dijkstra early once all selected stops are settled.
- Add time windows and multi-vehicle routing.

## Documentation

The full report, including algorithm traces, test results, runtime charts and screenshots, is in the `report/` folder.

## Author

Tanuj, 2501730312, B.Tech CSE, K.R. Mangalam University