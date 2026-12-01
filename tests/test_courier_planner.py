from __future__ import annotations

import itertools
import unittest
from pathlib import Path

from src.graph import CityGraph, nearest_neighbor_tsp, plan_delivery_route, tour_distance, two_opt_improve
from src.knapsack import knapsack_01_dp, knapsack_01_space_optimized
from src.models import DeliveryPoint, Parcel
from src.planner import load_scenario, run_planner
from src.sorting import insertion_sort, merge_sort, parcel_urgency_key, quick_sort


class TestSortingAlgorithms(unittest.TestCase):
    def setUp(self) -> None:
        self.parcels = [
            Parcel("P1", "A", 4, 40, deadline_hours=5, priority=3),
            Parcel("P2", "B", 2, 30, deadline_hours=2, priority=4),
            Parcel("P3", "C", 5, 60, deadline_hours=2, priority=5),
            Parcel("P4", "D", 3, 45, deadline_hours=2, priority=5),
            Parcel("P5", "E", 4, 40, deadline_hours=5, priority=3),
        ]

    def test_all_sorting_algorithms_match_expected_order(self) -> None:
        expected_ids = ["P4", "P3", "P2", "P1", "P5"]
        for fn in (merge_sort, quick_sort, insertion_sort):
            sorted_list = fn(self.parcels, key=parcel_urgency_key)
            self.assertEqual([p.parcel_id for p in sorted_list], expected_ids)

    def test_merge_sort_stability(self) -> None:
        res = merge_sort(self.parcels, key=lambda p: p.deadline_hours)
        self.assertEqual([p.parcel_id for p in res], ["P2", "P3", "P4", "P1", "P5"])

    def test_empty_and_single(self) -> None:
        self.assertEqual(merge_sort([]), [])
        single = [self.parcels[0]]
        self.assertEqual(merge_sort(single, key=parcel_urgency_key), single)


class TestKnapsackDP(unittest.TestCase):
    def setUp(self) -> None:
        self.parcels = [
            Parcel("P1", "A", 3, 25, 2, 4),
            Parcel("P2", "B", 4, 40, 3, 5),
            Parcel("P3", "C", 5, 55, 4, 3),
            Parcel("P4", "D", 6, 65, 5, 2),
        ]

    def test_knapsack_matches_bruteforce_optimum(self) -> None:
        cap = 9
        res = knapsack_01_dp(self.parcels, capacity=cap)


        best_val = 0
        for r in range(len(self.parcels) + 1):
            for subset in itertools.combinations(self.parcels, r):
                wt = sum(p.weight for p in subset)
                val = sum(p.value for p in subset)
                if wt <= cap and val > best_val:
                    best_val = val

        self.assertEqual(res.total_value, best_val)
        self.assertLessEqual(res.total_weight, cap)
        self.assertEqual(res.total_value, 95)

    def test_space_optimized_matches_2d_dp(self) -> None:
        cap = 10
        res_2d = knapsack_01_dp(self.parcels, capacity=cap)
        val_1d, sel_1d = knapsack_01_space_optimized(self.parcels, capacity=cap)
        self.assertEqual(val_1d, res_2d.total_value)
        self.assertLessEqual(sum(p.weight for p in sel_1d), cap)

    def test_zero_capacity_and_overweight(self) -> None:
        res_zero = knapsack_01_dp(self.parcels, capacity=0)
        self.assertEqual(res_zero.selected_parcels, [])
        self.assertEqual(res_zero.total_value, 0)

        res_small = knapsack_01_dp(self.parcels, capacity=2)
        self.assertEqual(res_small.selected_parcels, [])


class TestGraphAndRouting(unittest.TestCase):
    def setUp(self) -> None:
        self.graph = CityGraph(directed=False)
        for nid in ("D", "A", "B", "C"):
            self.graph.add_node(DeliveryPoint(nid, f"Node {nid}", 0.0, 0.0))
        self.graph.add_edge("D", "A", 4)
        self.graph.add_edge("D", "B", 10)
        self.graph.add_edge("A", "B", 3)
        self.graph.add_edge("B", "C", 2)
        self.graph.add_edge("A", "C", 8)

    def test_dijkstra_shortest_paths(self) -> None:
        dists, prev = self.graph.dijkstra("D")
        self.assertEqual(dists["A"], 4.0)
        self.assertEqual(dists["B"], 7.0)
        self.assertEqual(dists["C"], 9.0)
        self.assertEqual(CityGraph.reconstruct_path(prev, "D", "C"), ["D", "A", "B", "C"])

    def test_tsp_starts_and_ends_at_depot_and_visits_all_stops(self) -> None:
        plan, _ = plan_delivery_route(self.graph, depot="D", stops=["A", "B", "C"])
        self.assertEqual(plan.tour_sequence[0], "D")
        self.assertEqual(plan.tour_sequence[-1], "D")
        self.assertEqual(set(plan.tour_sequence), {"D", "A", "B", "C"})
        self.assertLessEqual(plan.optimized_distance, plan.total_distance + 1e-9)

    def test_disconnected_stop_raises(self) -> None:
        self.graph.add_node(DeliveryPoint("Z", "Isolated", 1.0, 1.0))
        with self.assertRaises(ValueError):
            plan_delivery_route(self.graph, depot="D", stops=["A", "Z"])

    def test_two_opt_never_worsens_tour(self) -> None:
        dist_matrix = {
            "D": {"D": 0, "A": 1, "B": 10, "C": 2},
            "A": {"D": 1, "A": 0, "B": 2, "C": 10},
            "B": {"D": 10, "A": 2, "B": 0, "C": 1},
            "C": {"D": 2, "A": 10, "B": 1, "C": 0},
        }
        bad_tour = ["D", "B", "A", "C", "D"]
        improved = two_opt_improve(bad_tour, dist_matrix)
        self.assertLess(tour_distance(improved, dist_matrix), tour_distance(bad_tour, dist_matrix))


class TestEndToEndPipeline(unittest.TestCase):
    def test_sample_datasets_run_cleanly(self) -> None:
        root = Path(__file__).resolve().parent.parent
        for rel in ("data/sample_small.json", "data/sample_gurugram.json"):
            name, depot, cap, graph, parcels = load_scenario(root / rel)
            report = run_planner(name, depot, cap, graph, parcels)
            self.assertGreater(len(report.packing_result.selected_parcels), 0)
            self.assertLessEqual(report.packing_result.total_weight, cap)
            self.assertEqual(report.route_plan.tour_sequence[0], depot)
            self.assertEqual(report.route_plan.tour_sequence[-1], depot)
            self.assertGreater(report.route_plan.total_distance, 0.0)


if __name__ == "__main__":
    unittest.main()
