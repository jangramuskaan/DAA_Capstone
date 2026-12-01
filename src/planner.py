from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Tuple

from .graph import CityGraph, plan_delivery_route
from .knapsack import format_dp_table_preview, knapsack_01_dp
from .models import DeliveryPoint, Parcel, PlannerReport
from .sorting import prioritize_parcels


def load_scenario(json_path: str | Path) -> Tuple[str, str, int, CityGraph, List[Parcel]]:
    path = Path(json_path)
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    scenario_name = data.get("scenario_name", path.stem)
    depot = data["depot"]
    capacity = int(data["vehicle_capacity"])
    directed = bool(data.get("directed", False))

    graph = CityGraph(directed=directed)
    for node_data in data["nodes"]:
        graph.add_node(
            DeliveryPoint(
                node_id=node_data["id"],
                name=node_data.get("name", node_data["id"]),
                x=float(node_data.get("x", 0.0)),
                y=float(node_data.get("y", 0.0)),
            )
        )

    for edge_data in data["edges"]:
        graph.add_edge(edge_data["u"], edge_data["v"], float(edge_data["weight"]))

    parcels = [
        Parcel(
            parcel_id=p["parcel_id"],
            destination=p["destination"],
            weight=int(p["weight"]),
            value=int(p["value"]),
            deadline_hours=int(p["deadline_hours"]),
            priority=int(p["priority"]),
            description=p.get("description", ""),
        )
        for p in data["parcels"]
    ]

    return scenario_name, depot, capacity, graph, parcels


def run_planner(
    scenario_name: str,
    depot: str,
    capacity: int,
    graph: CityGraph,
    parcels: List[Parcel],
    sorting_algorithm: str = "merge",
    use_priority_bonus: bool = False,
) -> PlannerReport:
    pipeline_start = time.perf_counter()


    t_sort = time.perf_counter()
    sorted_parcels = prioritize_parcels(parcels, algorithm=sorting_algorithm)
    sort_ms = (time.perf_counter() - t_sort) * 1000.0


    packing_result = knapsack_01_dp(
        sorted_parcels,
        capacity=capacity,
        use_priority_bonus=use_priority_bonus,
    )


    stops = [p.destination for p in packing_result.selected_parcels]
    route_plan, dist_matrix = plan_delivery_route(graph, depot=depot, stops=stops)

    total_ms = (time.perf_counter() - pipeline_start) * 1000.0

    return PlannerReport(
        scenario_name=scenario_name,
        depot=depot,
        vehicle_capacity=capacity,
        sorted_parcels=sorted_parcels,
        sorting_algorithm=sorting_algorithm,
        sorting_runtime_ms=sort_ms,
        packing_result=packing_result,
        route_plan=route_plan,
        shortest_distance_matrix=dist_matrix,
        total_pipeline_ms=total_ms,
    )


def format_report(report: PlannerReport, graph: CityGraph, include_dp_table: bool = True) -> str:
    lines: List[str] = []
    bar = "=" * 82
    sub = "-" * 82

    lines.append(bar)
    lines.append("MINI-COURIER PLANNER - EXECUTION REPORT")
    lines.append("Course: Design & Analysis of Algorithms (ETCCDA302) | K.R. Mangalam University")
    lines.append("Student: Aman Saklani | Roll No: 2501410042 | Faculty: Dr. Shweta Agarwal")
    lines.append(bar)
    lines.append(f"Scenario         : {report.scenario_name}")
    lines.append(f"Depot Node       : {report.depot} ({graph.nodes[report.depot].name})")
    lines.append(f"Vehicle Capacity : {report.vehicle_capacity} kg")
    lines.append(f"Graph Size       : {graph.num_vertices} vertices, {graph.num_edges} edges")
    lines.append(f"Total Parcels    : {len(report.sorted_parcels)}")
    lines.append("")


    lines.append(f"[PHASE 2A] PARCEL PRIORITIZATION ({report.sorting_algorithm.upper()} SORT)")
    lines.append(sub)
    lines.append(f"{'Rank':<5} {'ID':<7} {'Dest':<6} {'Wt(kg)':<7} {'Val':<6} {'Deadline':<9} {'Prio':<5} {'Density':<8} {'Description'}")
    for idx, p in enumerate(report.sorted_parcels, start=1):
        lines.append(
            f"{idx:<5} {p.parcel_id:<7} {p.destination:<6} {p.weight:<7} "
            f"{p.value:<6} {str(p.deadline_hours) + 'h':<9} {p.priority:<5} "
            f"{p.value / p.weight:<8.2f} {p.description}"
        )
    lines.append(f"Sorting Runtime  : {report.sorting_runtime_ms:.4f} ms")
    lines.append("")


    pack = report.packing_result
    lines.append("[PHASE 2B] OPTIMAL PACKING PLAN (0/1 KNAPSACK DYNAMIC PROGRAMMING)")
    lines.append(sub)
    lines.append(f"Selected Parcels : {len(pack.selected_parcels)} / {len(report.sorted_parcels)}")
    lines.append(f"Total Weight     : {pack.total_weight} / {pack.capacity} kg ({pack.utilization_pct:.1f}% utilized)")
    lines.append(f"Total Value      : {pack.total_value}")
    lines.append("Loaded Manifest  :")
    for p in pack.selected_parcels:
        dest_name = graph.nodes[p.destination].name
        lines.append(f"  - {p.parcel_id} -> {p.destination} ({dest_name}) | wt={p.weight} kg | val={p.value} | deadline={p.deadline_hours}h | prio={p.priority}")
    if pack.deferred_parcels:
        lines.append("Deferred Parcels :")
        for p in pack.deferred_parcels:
            lines.append(f"  - {p.parcel_id} -> {p.destination} | wt={p.weight} kg | val={p.value} | deadline={p.deadline_hours}h")
    lines.append(f"Knapsack Runtime : {pack.runtime_ms:.4f} ms")
    if include_dp_table:
        lines.append("")
        lines.append("DP Table Preview (rows = sorted items, cols = capacity in kg):")
        lines.append(format_dp_table_preview(report.sorted_parcels, pack.dp_table))
    lines.append("")


    rp = report.route_plan
    lines.append("[PHASE 3] ROUTE MAKER (DIJKSTRA SHORTEST PATHS + NEAREST-NEIGHBOR TSP)")
    lines.append(sub)
    lines.append(f"Delivery Stops   : {', '.join(rp.stops_to_visit) if rp.stops_to_visit else '(None)'}")
    lines.append("")
    lines.append("All-Pairs Shortest Distance Matrix (km) among Active Stops:")
    active_nodes = [report.depot] + rp.stops_to_visit
    matrix_header = f"{'From/To':<8} " + " ".join(f"{n:>7}" for n in active_nodes)
    lines.append(matrix_header)
    for u in active_nodes:
        row_str = f"{u:<8} " + " ".join(f"{report.shortest_distance_matrix[u][v]:>7.1f}" for v in active_nodes)
        lines.append(row_str)
    lines.append("")

    lines.append("Nearest-Neighbor TSP Tour:")
    lines.append(f"  Stop Sequence  : {' -> '.join(rp.tour_sequence)}")
    lines.append(f"  Road Traversal : {' -> '.join(rp.expanded_road_path)}")
    lines.append("  Leg Breakdown  :")
    for idx, leg in enumerate(rp.legs, start=1):
        lines.append(
            f"    Leg {idx}: {leg.from_stop} -> {leg.to_stop} "
            f"({leg.distance:.1f} km via {' -> '.join(leg.shortest_path_nodes)})"
        )
    lines.append(f"Total NN Route Distance   : {rp.total_distance:.2f} km")
    lines.append(f"2-Opt Refined Sequence    : {' -> '.join(rp.optimized_tour_sequence)}")
    lines.append(f"2-Opt Refined Distance    : {rp.optimized_distance:.2f} km")
    lines.append(f"Dijkstra Runtime          : {rp.dijkstra_runtime_ms:.4f} ms")
    lines.append(f"Nearest-Neighbor Runtime  : {rp.tsp_runtime_ms:.4f} ms")
    lines.append(f"2-Opt Refinement Runtime  : {rp.two_opt_runtime_ms:.4f} ms")
    lines.append("")
    lines.append(f"TOTAL END-TO-END PIPELINE RUNTIME: {report.total_pipeline_ms:.4f} ms")
    lines.append(bar)

    return "\n".join(lines)
