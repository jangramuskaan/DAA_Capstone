from __future__ import annotations

import csv
import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List

from .graph import CityGraph, plan_delivery_route
from .knapsack import knapsack_01_dp, knapsack_01_space_optimized
from .models import DeliveryPoint, Parcel
from .sorting import insertion_sort, merge_sort, parcel_urgency_key, quick_sort


def generate_synthetic_parcels(count: int, num_stops: int, seed: int = 42) -> List[Parcel]:
    rng = random.Random(seed)
    parcels: List[Parcel] = []
    for i in range(1, count + 1):
        stop_idx = rng.randint(1, max(1, num_stops - 1))
        parcels.append(
            Parcel(
                parcel_id=f"P{i:04d}",
                destination=f"N{stop_idx}",
                weight=rng.randint(2, 25),
                value=rng.randint(20, 200),
                deadline_hours=rng.randint(1, 24),
                priority=rng.randint(1, 5),
                description=f"Synthetic parcel {i}",
            )
        )
    return parcels


def generate_synthetic_graph(num_vertices: int, seed: int = 42) -> CityGraph:
    rng = random.Random(seed)
    graph = CityGraph(directed=False)
    coords: Dict[str, tuple[float, float]] = {}

    for i in range(num_vertices):
        nid = "DEPOT" if i == 0 else f"N{i}"
        x = round(rng.uniform(0, 50), 2)
        y = round(rng.uniform(0, 50), 2)
        coords[nid] = (x, y)
        graph.add_node(DeliveryPoint(node_id=nid, name=f"Zone {nid}", x=x, y=y))

    node_ids = list(graph.nodes.keys())

    for i in range(num_vertices - 1):
        u, v = node_ids[i], node_ids[i + 1]
        d = math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1])
        graph.add_edge(u, v, round(max(1.0, d * rng.uniform(1.0, 1.25)), 2))


    existing = {tuple(sorted((node_ids[i], node_ids[i + 1]))) for i in range(num_vertices - 1)}
    target_extra = num_vertices * 2
    attempts = 0
    added = 0
    while added < target_extra and attempts < target_extra * 5:
        attempts += 1
        u, v = rng.sample(node_ids, 2)
        key = tuple(sorted((u, v)))
        if key in existing:
            continue
        existing.add(key)
        d = math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1])
        graph.add_edge(u, v, round(max(1.0, d * rng.uniform(1.0, 1.3)), 2))
        added += 1

    return graph


def run_benchmarks(output_dir: str | Path = "outputs") -> Dict[str, object]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)


    sort_sizes = [50, 150, 300, 600, 1000]
    merge_times: List[float] = []
    quick_times: List[float] = []
    insertion_times: List[float] = []

    for n in sort_sizes:
        parcels = generate_synthetic_parcels(n, num_stops=20, seed=100 + n)

        t0 = time.perf_counter()
        merge_sort(parcels, key=parcel_urgency_key)
        merge_times.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        quick_sort(parcels, key=parcel_urgency_key)
        quick_times.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        insertion_sort(parcels, key=parcel_urgency_key)
        insertion_times.append((time.perf_counter() - t0) * 1000.0)


    knap_sizes = [20, 50, 100, 200, 300]
    knap_capacity = 250
    dp_2d_times: List[float] = []
    dp_1d_times: List[float] = []

    for n in knap_sizes:
        parcels = generate_synthetic_parcels(n, num_stops=15, seed=200 + n)
        res_2d = knapsack_01_dp(parcels, capacity=knap_capacity)
        dp_2d_times.append(res_2d.runtime_ms)

        t0 = time.perf_counter()
        knapsack_01_space_optimized(parcels, capacity=knap_capacity)
        dp_1d_times.append((time.perf_counter() - t0) * 1000.0)


    graph_sizes = [10, 20, 40, 60, 80]
    dijkstra_times: List[float] = []
    nn_times: List[float] = []
    two_opt_times: List[float] = []
    nn_distances: List[float] = []
    two_opt_distances: List[float] = []

    for v in graph_sizes:
        graph = generate_synthetic_graph(v, seed=300 + v)
        stops = [f"N{i}" for i in range(1, v // 2 + 1)]
        plan, _ = plan_delivery_route(graph, depot="DEPOT", stops=stops)
        dijkstra_times.append(plan.dijkstra_runtime_ms)
        nn_times.append(plan.tsp_runtime_ms)
        two_opt_times.append(plan.two_opt_runtime_ms)
        nn_distances.append(round(plan.total_distance, 2))
        two_opt_distances.append(round(plan.optimized_distance, 2))

    results: Dict[str, object] = {
        "sorting": {
            "sizes": sort_sizes,
            "merge_ms": [round(x, 3) for x in merge_times],
            "quick_ms": [round(x, 3) for x in quick_times],
            "insertion_ms": [round(x, 3) for x in insertion_times],
        },
        "knapsack": {
            "capacity": knap_capacity,
            "n_values": knap_sizes,
            "dp_2d_ms": [round(x, 3) for x in dp_2d_times],
            "dp_1d_ms": [round(x, 3) for x in dp_1d_times],
        },
        "routing": {
            "vertices": graph_sizes,
            "dijkstra_ms": [round(x, 3) for x in dijkstra_times],
            "nn_tsp_ms": [round(x, 3) for x in nn_times],
            "two_opt_ms": [round(x, 3) for x in two_opt_times],
            "nn_distance": nn_distances,
            "two_opt_distance": two_opt_distances,
        },
    }


    with (out / "benchmark_results.json").open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)


    with (out / "benchmark_summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Category", "Size", "Metric_1", "Value_1", "Metric_2", "Value_2", "Metric_3", "Value_3"])
        for i, n in enumerate(sort_sizes):
            writer.writerow(["Sorting", n, "MergeSort_ms", results["sorting"]["merge_ms"][i],
                             "QuickSort_ms", results["sorting"]["quick_ms"][i],
                             "InsertionSort_ms", results["sorting"]["insertion_ms"][i]])
        for i, n in enumerate(knap_sizes):
            writer.writerow(["Knapsack", f"n={n},W={knap_capacity}", "2D_DP_ms", results["knapsack"]["dp_2d_ms"][i],
                             "1D_DP_ms", results["knapsack"]["dp_1d_ms"][i], "", ""])
        for i, v in enumerate(graph_sizes):
            writer.writerow(["Routing", f"V={v}", "Dijkstra_ms", results["routing"]["dijkstra_ms"][i],
                             "NN_TSP_km", results["routing"]["nn_distance"][i],
                             "2Opt_km", results["routing"]["two_opt_distance"][i]])

    return results
