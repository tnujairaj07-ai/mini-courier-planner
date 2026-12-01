import copy
import itertools
import json
import random
import unittest
from pathlib import Path

from algorithms import (
    merge_sort,
    parcel_key,
    knapsack,
    dijkstra,
    nearest_neighbor,
)
from main import plan


def make_parcel(pid, weight, priority, destination="A"):
    return {
        "id": pid,
        "destination": destination,
        "weight": weight,
        "priority": priority,
        "deadline": 1,
    }


class PlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parent / "data" / "sample.json"
        cls.sample = json.loads(path.read_text(encoding="utf-8"))

    def test_sample(self):
        result = plan(self.sample)

        self.assertEqual(result["score"], 22)
        self.assertEqual(result["weight"], 7)
        self.assertEqual(
            {p["id"] for p in result["selected"]},
            {"P1", "P3", "P4"}
        )
        self.assertEqual(result["distance"], 20)

        road = result["road_route"]
        actual = sum(
            self.sample["graph"][u][v]
            for u, v in zip(road, road[1:])
        )
        self.assertEqual(actual, result["distance"])

    def test_sorting_and_stability(self):
        parcels = [
            make_parcel("first", 1, 5),
            make_parcel("second", 1, 5),
            make_parcel("third", 1, 9),
        ]
        result = merge_sort(parcels)

        self.assertEqual(
            result,
            sorted(parcels, key=parcel_key)
        )
        self.assertEqual(
            [p["id"] for p in result],
            ["third", "first", "second"]
        )

    def test_empty_and_zero_capacity(self):
        self.assertEqual(knapsack([], 5)[1], 0)
        self.assertEqual(
            knapsack([make_parcel("P", 2, 8)], 0)[1],
            0
        )

    def test_all_overweight(self):
        selected, score, _ = knapsack(
            [make_parcel("P", 10, 20)], 3
        )
        self.assertEqual(selected, [])
        self.assertEqual(score, 0)

    def test_dijkstra_indirect_path(self):
        graph = {
            "O": {"A": 10, "B": 2},
            "A": {"O": 10, "B": 3},
            "B": {"O": 2, "A": 3},
        }
        distance, _ = dijkstra(graph, "O")
        self.assertEqual(distance["A"], 5)

    def test_disconnected_parcel(self):
        data = copy.deepcopy(self.sample)
        data["graph"]["X"] = {}
        data["parcels"].append(
            make_parcel("PX", 1, 100, "X")
        )
        result = plan(data)
        self.assertEqual(
            [p["id"] for p in result["rejected"]],
            ["PX"]
        )

    def test_negative_edge_rejected(self):
        data = copy.deepcopy(self.sample)
        data["graph"]["O"]["A"] = -4
        data["graph"]["A"]["O"] = -4

        with self.assertRaises(ValueError):
            plan(data)

    def test_duplicate_destination(self):
        route, length = nearest_neighbor(
            "O",
            ["A", "A"],
            {
                "O": {"O": 0, "A": 3},
                "A": {"O": 3, "A": 0},
            }
        )
        self.assertEqual(route, ["O", "A", "O"])
        self.assertEqual(length, 6)

    def test_knapsack_against_bruteforce(self):
        rng = random.Random(42)

        for _ in range(20):
            parcels = [
                make_parcel(
                    str(i),
                    rng.randint(1, 6),
                    rng.randint(1, 15)
                )
                for i in range(8)
            ]
            capacity = rng.randint(0, 15)

            selected, score, _ = knapsack(
                parcels, capacity
            )

            expected = 0

            for mask in itertools.product(
                (0, 1), repeat=len(parcels)
            ):
                weight = sum(
                    p["weight"] * chosen
                    for p, chosen in zip(parcels, mask)
                )
                value = sum(
                    p["priority"] * chosen
                    for p, chosen in zip(parcels, mask)
                )

                if weight <= capacity:
                    expected = max(expected, value)

            self.assertEqual(score, expected)
            self.assertLessEqual(
                sum(p["weight"] for p in selected),
                capacity
            )


if __name__ == "__main__":
    unittest.main()