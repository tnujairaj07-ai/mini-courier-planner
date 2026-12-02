# Mini-Courier Planner

**Course:** Design & Analysis of Algorithms (ETCCDA302)
**University:** K.R. Mangalam University, Gurugram, Haryana
**Faculty:** Dr. Shweta Agarwal
**Student:** Tanuj | **Roll No.:** 2501730312

## Project Overview

Mini-Courier Planner is a Python prototype of a courier planning system. Given a list of parcels, a vehicle capacity and a road network, it:

1. Sorts the parcels by priority and deadline.
2. Chooses the best set of parcels for one delivery trip.
3. Finds shortest road paths between delivery points.
4. Builds an approximate delivery route that starts and ends at the depot.
5. Measures the runtime of each major step.

It can be used in two ways:

- **Web app (`app.py`)**: a simple browser interface. Anyone can add parcels, places and roads while the program is running, then press one button to get the load list, route and map. No coding or JSON editing is needed.
- **Command line (`main.py`)**: runs the planner on a JSON dataset and prints a full technical trace.

Both use the same algorithms and the same `plan()` function, so results are identical.

## Features

- Add, remove and view parcels at runtime.
- Add places, add or update roads, and see them on a map.
- Change the vehicle capacity and starting depot.
- Plain-language result: which parcels to load, and a step-by-step delivery route.
- Route drawn on a map, with the route highlighted.
- Parcels with no road to their destination are excluded and reported clearly.
- Input validation with clear error messages (for example, negative road distances).
- Open, save and download datasets and plans.
- A "Technical details" section with sorted parcels, DP table and per-step timings.
- Unit tests and runtime benchmarks.

## Algorithms Used

| Task | Algorithm | Time complexity |
|---|---|---|
| Parcel sorting | Merge sort | O(n log n) |
| Parcel selection | 0/1 knapsack, dynamic programming | O(nC) |
| Shortest paths | Dijkstra with a min-heap | O((V + E) log V) |
| Delivery order | Nearest-neighbour TSP heuristic | O(k²) |

Where n is the number of eligible parcels, C is the vehicle capacity, V and E are the graph's vertices and edges, and k is the number of delivery stops.

## How It Works

1. Load the dataset (from a JSON file or from the web form) and validate it.
2. Run Dijkstra from the depot to find which destinations are reachable.
3. Merge-sort the reachable parcels (highest priority first, earlier deadline breaks ties).
4. Run the knapsack DP to pick the set with the highest total priority within the capacity.
5. Run Dijkstra from each selected stop to get stop-to-stop shortest distances.
6. Build the delivery tour with nearest neighbour, then return to the depot.
7. Expand each leg into the actual road path and show the results and timings.

## Project Structure

```text
mini-courier-planner/
├── app.py               # Web interface (Streamlit)
├── main.py              # validate(), plan() pipeline and command-line entry point
├── algorithms.py        # Merge sort, knapsack, Dijkstra, nearest neighbour
├── benchmark.py         # Runtime experiments and chart
├── test_project.py      # Unit tests
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   ├── sample.json      # Sample dataset
│   └── bad.json         # Edge case: unreachable parcel
├── results/
│   ├── runtime.csv
│   ├── runtime_chart.png
│   └── sample_output.txt
├── screenshots/
└── report/
```

| File | Role |
|---|---|
| `algorithms.py` | The four core algorithms. It knows nothing about files or screens. |
| `main.py` | Validates input, runs the algorithms in order, times each step, and prints results from the command line. |
| `app.py` | Browser interface. It collects data, calls `plan()` from `main.py`, and displays the result. |
| `benchmark.py` | Generates random datasets and records runtimes. |
| `test_project.py` | Automated correctness tests. |

## Requirements

- Python 3.10 or later (recommended for Streamlit)
- matplotlib (runtime chart and route map)
- streamlit (web app)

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
streamlit
```

## How to Run

### Web app (recommended for non-technical users)

```bash
streamlit run app.py
```

A browser tab opens. Then:

1. **Parcels tab:** add parcels (destination, weight, importance, deadline day). Leave the ID empty for an automatic ID.
2. **Places & roads tab:** add new places and connect them with roads. Check the map and the warnings.
3. **Plan delivery tab:** press **Plan my delivery** to see the parcels to load, the route steps, the map and the total distance.
4. Use the sidebar to change the capacity and depot, reset to the sample data, open a saved dataset, or save the current data.

Notes: changing any data clears the previous plan, so press the button again. Data is lost when the page is refreshed, unless you use **Save current data**.

### Command line

Run the planner on the sample dataset, including the DP table:

```bash
python main.py data/sample.json --show-dp
```

Save the output to a file:

```bash
python main.py data/sample.json --show-dp > results/sample_output.txt
```

Run the edge-case dataset (a parcel to a place with no road):

```bash
python main.py data/bad.json
```

### Tests and benchmarks

```bash
python -m unittest -v
python benchmark.py
```

The benchmark creates `results/runtime.csv` and `results/runtime_chart.png`.

## Dataset Format

Datasets are JSON files. The web app can open and save the same format.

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

In the web form, "Importance" is `priority` (higher means more important) and "Deliver by day" is `deadline` (smaller means earlier).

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

## Edge Cases and Error Handling

| Situation | Behaviour |
|---|---|
| Parcel destination has no road from the depot | Parcel is excluded and listed as unreachable (try `data/bad.json`) |
| Negative or invalid road distance | Input is rejected with a clear message |
| Duplicate parcel ID | Rejected |
| Unknown destination or depot | Rejected |
| Capacity 0, or all parcels too heavy | No parcels are loaded, and the app says so |
| Parcels that do not fit | Listed as "not loaded this trip" |

## Performance Testing

`benchmark.py` generates random connected datasets from 20 to 1,000 parcels. It records the median runtime of these steps:

- Depot Dijkstra
- Merge sort
- Knapsack DP
- Dijkstra from the selected stops
- Nearest neighbour

Results are in `results/runtime.csv` and `results/runtime_chart.png`. Timings depend on your machine, so run `benchmark.py` yourself and record your Python version, CPU and RAM in the report. The web app's "Technical details" section also shows the runtime of each step for the current dataset.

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
- The web app serves one user at a time, and data is kept only for the current browser session unless saved.

## Possible Improvements

- Use a 1-D knapsack array to reduce memory.
- Improve the route with 2-opt.
- Stop Dijkstra early once all selected stops are settled.
- Add time windows and multi-vehicle routing.
- Add parcel editing and persistent storage to the web app.

## Documentation

The full report, including algorithm traces, test results, runtime charts and screenshots, is in the `report/` folder.

## Author

Tanuj, 2501730312, B.Tech CSE, K.R. Mangalam University