from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
from matplotlib.patches import Patch
import matplotlib.pyplot as plt

from .graph import CityGraph
from .models import PlannerReport


def plot_delivery_route(report: PlannerReport, graph: CityGraph, output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 7), dpi=150)
    ax.set_title(
        f"Mini-Courier Planner: Delivery Route ({report.scenario_name})\n"
        f"NN TSP Distance: {report.route_plan.total_distance:.1f} km | "
        f"2-Opt Distance: {report.route_plan.optimized_distance:.1f} km",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )


    drawn_edges = set()
    for u, neighbors in graph.adjacency.items():
        pu = graph.nodes[u]
        for v, w in neighbors:
            edge_key = tuple(sorted((u, v))) if not graph.directed else (u, v)
            if edge_key in drawn_edges:
                continue
            drawn_edges.add(edge_key)
            pv = graph.nodes[v]
            ax.plot([pu.x, pv.x], [pu.y, pv.y], color="#cbd5e1", linewidth=1.6, zorder=1)
            mx, my = (pu.x + pv.x) / 2.0, (pu.y + pv.y) / 2.0
            ax.text(mx, my, f"{w:g}", fontsize=8, color="#64748b", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.75))


    for idx, leg in enumerate(report.route_plan.legs, start=1):
        path = leg.shortest_path_nodes
        for k in range(len(path) - 1):
            p1 = graph.nodes[path[k]]
            p2 = graph.nodes[path[k + 1]]
            ax.annotate(
                "",
                xy=(p2.x, p2.y),
                xytext=(p1.x, p1.y),
                arrowprops=dict(arrowstyle="-|>", color="#2563eb", lw=2.4, shrinkA=10, shrinkB=10, mutation_scale=14),
                zorder=3,
            )


    active_stops = set(report.route_plan.stops_to_visit)
    stop_order: Dict[str, List[int]] = {}
    for idx, node_id in enumerate(report.route_plan.tour_sequence[:-1]):
        if node_id != report.depot:
            stop_order.setdefault(node_id, []).append(idx)

    for node_id, point in graph.nodes.items():
        if node_id == report.depot:
            ax.scatter(point.x, point.y, s=260, c="#dc2626", marker="s", edgecolors="black", zorder=5, label="Depot")
            label = f"{node_id}\n({point.name})\n[DEPOT]"
        elif node_id in active_stops:
            order_str = ",".join(str(x) for x in stop_order.get(node_id, []))
            ax.scatter(point.x, point.y, s=200, c="#16a34a", marker="o", edgecolors="black", zorder=5)
            label = f"{node_id} [#{order_str}]\n({point.name})"
        else:
            ax.scatter(point.x, point.y, s=120, c="#94a3b8", marker="o", edgecolors="#475569", zorder=4)
            label = f"{node_id}\n({point.name})"

        ax.text(point.x, point.y + 0.45, label, fontsize=8.5, fontweight="bold", ha="center", va="bottom", zorder=6)


    ax.scatter([], [], s=180, c="#dc2626", marker="s", edgecolors="black", label="Depot")
    ax.scatter([], [], s=160, c="#16a34a", marker="o", edgecolors="black", label="Selected Delivery Stop")
    ax.scatter([], [], s=110, c="#94a3b8", marker="o", edgecolors="#475569", label="Unvisited Node")
    ax.plot([], [], color="#2563eb", lw=2.4, label="Planned Route (Dijkstra + NN TSP)")

    handles, labels = ax.get_legend_handles_labels()

    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys(), loc="upper left", frameon=True, fontsize=8.5)

    ax.set_xlabel("East-West Coordinate (km)")
    ax.set_ylabel("North-South Coordinate (km)")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.margins(0.15)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_knapsack_packing(report: PlannerReport, output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    pack = report.packing_result
    selected_ids = {p.parcel_id for p in pack.selected_parcels}

    parcels = report.sorted_parcels
    ids = [p.parcel_id for p in parcels]
    weights = [p.weight for p in parcels]
    values = [p.value for p in parcels]
    colors = ["#16a34a" if p.parcel_id in selected_ids else "#cbd5e1" for p in parcels]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.2), dpi=150)
    fig.suptitle(
        f"0/1 Knapsack Packing Plan ({report.scenario_name}) — "
        f"Loaded {pack.total_weight}/{pack.capacity} kg ({pack.utilization_pct:.1f}%), Value={pack.total_value}",
        fontsize=12,
        fontweight="bold",
    )


    bars = ax1.bar(ids, values, color=colors, edgecolor="#334155")
    ax1.set_title("Parcel Value & Selection Decision (Sorted by Urgency)")
    ax1.set_xlabel("Parcel ID (Left = Highest Priority / Earliest Deadline)")
    ax1.set_ylabel("Parcel Value")
    ax1.tick_params(axis="x", rotation=45)
    for bar, w in zip(bars, weights):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5, f"{w}kg", ha="center", va="bottom", fontsize=7.5)

    ax1.legend(
        handles=[
            Patch(facecolor="#16a34a", edgecolor="#334155", label="Selected for Trip"),
            Patch(facecolor="#cbd5e1", edgecolor="#334155", label="Deferred"),
        ],
        loc="upper right",
        fontsize=8.5,
    )
    ax1.grid(axis="y", linestyle="--", alpha=0.35)


    loaded_wt = pack.total_weight
    free_wt = max(0, pack.capacity - loaded_wt)
    ax2.barh(["Vehicle Capacity"], [loaded_wt], color="#2563eb", label=f"Loaded ({loaded_wt} kg)")
    ax2.barh(["Vehicle Capacity"], [free_wt], left=[loaded_wt], color="#e2e8f0", label=f"Remaining ({free_wt} kg)")
    ax2.set_xlim(0, max(pack.capacity * 1.1, 1))
    ax2.set_xlabel("Weight (kg)")
    ax2.set_title("Vehicle Capacity Utilization")
    ax2.legend(loc="lower right", fontsize=9)
    ax2.text(loaded_wt / 2 if loaded_wt > 0 else 0.5, 0, f"{pack.utilization_pct:.1f}%", color="white", fontweight="bold", ha="center", va="center")

    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_benchmark_results(results: Dict[str, object], output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(2, 2, figsize=(13, 9), dpi=150)
    fig.suptitle(
        "Mini-Courier Planner — Phase 4 Algorithm Runtime & Optimization Benchmarks\n"
        "Aman Saklani (Roll No: 2501410042) | DAA Capstone (ETCCDA302)",
        fontsize=12.5,
        fontweight="bold",
    )


    ax = axes[0, 0]
    s_data = results["sorting"]
    sizes = s_data["sizes"]
    ax.plot(sizes, s_data["merge_ms"], marker="o", label="Merge Sort O(n log n)", lw=2)
    ax.plot(sizes, s_data["quick_ms"], marker="s", label="Quick Sort O(n log n) avg", lw=2)
    ax.plot(sizes, s_data["insertion_ms"], marker="^", label="Insertion Sort O(n^2)", lw=2)
    ax.set_title("1. Parcel Sorting Runtime Scaling")
    ax.set_xlabel("Number of Parcels (n)")
    ax.set_ylabel("Runtime (ms)")
    ax.legend(fontsize=8.5)
    ax.grid(True, linestyle="--", alpha=0.4)


    ax = axes[0, 1]
    k_data = results["knapsack"]
    k_sizes = k_data["n_values"]
    ax.plot(k_sizes, k_data["dp_2d_ms"], marker="o", label="2D DP Table O(n*W) space", lw=2)
    ax.plot(k_sizes, k_data["dp_1d_ms"], marker="s", label="1D Space-Optimized DP O(W) space", lw=2)
    ax.set_title(f"2. 0/1 Knapsack DP Scaling (Capacity W={k_data['capacity']})")
    ax.set_xlabel("Number of Parcels (n)")
    ax.set_ylabel("Runtime (ms)")
    ax.legend(fontsize=8.5)
    ax.grid(True, linestyle="--", alpha=0.4)


    ax = axes[1, 0]
    g_data = results["routing"]
    v_sizes = g_data["vertices"]
    ax.plot(v_sizes, g_data["dijkstra_ms"], marker="o", label="Dijkstra Matrix O(k(V+E) log V)", lw=2)
    ax.plot(v_sizes, g_data["nn_tsp_ms"], marker="s", label="Nearest-Neighbor TSP O(k^2)", lw=2)
    ax.plot(v_sizes, g_data["two_opt_ms"], marker="^", label="2-Opt Refinement", lw=2)
    ax.set_title("3. Graph Shortest-Path & TSP Scaling")
    ax.set_xlabel("Graph Vertices (V) [Stops k = V/2]")
    ax.set_ylabel("Runtime (ms)")
    ax.legend(fontsize=8.5)
    ax.grid(True, linestyle="--", alpha=0.4)


    ax = axes[1, 1]
    x_pos = range(len(v_sizes))
    width = 0.36
    ax.bar([x - width / 2 for x in x_pos], g_data["nn_distance"], width=width, label="Nearest-Neighbor Tour", color="#f59e0b")
    ax.bar([x + width / 2 for x in x_pos], g_data["two_opt_distance"], width=width, label="2-Opt Improved Tour", color="#16a34a")
    ax.set_title("4. Route Quality: Nearest-Neighbor vs 2-Opt Optimization")
    ax.set_xticks(list(x_pos))
    ax.set_xticklabels([f"V={v}" for v in v_sizes])
    ax.set_ylabel("Total Tour Distance (km)")
    ax.legend(fontsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
