from __future__ import annotations

import argparse
from pathlib import Path

from src.benchmark import run_benchmarks
from src.planner import format_report, load_scenario, run_planner
from src.visualizer import plot_benchmark_results, plot_delivery_route, plot_knapsack_packing


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Mini-Courier Planner — Integrated DAA Capstone Prototype (Aman Saklani, 2501410042)"
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default="data/sample_small.json",
        help="Path to the scenario JSON dataset (default: data/sample_small.json)",
    )
    parser.add_argument(
        "--sort",
        type=str,
        choices=["merge", "quick", "insertion"],
        default="merge",
        help="Sorting algorithm for parcel prioritization (default: merge)",
    )
    parser.add_argument(
        "--priority-bonus",
        action="store_true",
        help="Include small urgency/priority bonus in Knapsack scoring for tie enhancement",
    )
    parser.add_argument(
        "--no-dp-table",
        action="store_true",
        help="Suppress printing the DP table preview in terminal output",
    )
    parser.add_argument(
        "--save-charts",
        action="store_true",
        help="Generate route map and knapsack packing charts in outputs/",
    )
    parser.add_argument(
        "--save-trace",
        type=str,
        default="",
        help="Optional file path to save the full text execution report",
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run Phase 4 scaling benchmarks and generate runtime comparison charts",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="outputs",
        help="Directory for generated charts and benchmark artifacts (default: outputs)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)


    scenario_name, depot, capacity, graph, parcels = load_scenario(args.dataset)
    report = run_planner(
        scenario_name=scenario_name,
        depot=depot,
        capacity=capacity,
        graph=graph,
        parcels=parcels,
        sorting_algorithm=args.sort,
        use_priority_bonus=args.priority_bonus,
    )

    formatted = format_report(report, graph, include_dp_table=not args.no_dp_table)
    print(formatted)

    if args.save_trace:
        trace_path = Path(args.save_trace)
        trace_path.parent.mkdir(parents=True, exist_ok=True)
        trace_path.write_text(formatted, encoding="utf-8")
        print(f"\n[Saved] Execution trace -> {trace_path}")

    if args.save_charts:
        stem = Path(args.dataset).stem
        route_img = plot_delivery_route(report, graph, out_dir / f"{stem}_route_map.png")
        pack_img = plot_knapsack_packing(report, out_dir / f"{stem}_packing_plan.png")
        print(f"[Saved] Route map chart    -> {route_img}")
        print(f"[Saved] Packing plan chart -> {pack_img}")

    if args.benchmark:
        print("\nRunning Phase 4 Performance Benchmarks...")
        bench_results = run_benchmarks(output_dir=out_dir)
        bench_img = plot_benchmark_results(bench_results, out_dir / "runtime_comparison.png")
        print(f"[Saved] Benchmark JSON     -> {out_dir / 'benchmark_results.json'}")
        print(f"[Saved] Benchmark CSV      -> {out_dir / 'benchmark_summary.csv'}")
        print(f"[Saved] Benchmark chart    -> {bench_img}")


if __name__ == "__main__":
    main()
