# Mini-Courier Planner — DAA Capstone Project

**Course:** Design & Analysis of Algorithms (`ETCCDA302`)  

**Programme:** B.Tech CSE CyberSecurity

**Faculty:** Vishwanil Suman 

**Student Name:** Muskaan Jangra 

**Roll No:** 2501410046

---

## Overview

**Mini-Courier Planner** is an integrated Python prototype that models an intelligent last-mile courier dispatch system. Given a weighted road network, a depot, vehicle weight capacity, and a list of parcels with deadlines, priorities, weights, and values, the planner executes a three-stage algorithmic pipeline:

1. **Parcel Prioritization (Sorting):** Ranks parcels by urgency `(deadline_hours, -priority, -value/weight, parcel_id)` using **Merge Sort** ($O(n \log n)$ stable divide-and-conquer), alongside **Quick Sort** and **Insertion Sort** implementations for Phase 4 benchmarking.
2. **Optimal Packing Plan (Dynamic Programming):** Solves the **0/1 Knapsack** problem ($O(nW)$) using a 2D DP table with exact backtracking to select the highest-value parcel subset fitting within the vehicle's weight capacity $W$ (with a 1D $O(W)$-space version benchmarked in Phase 4).
3. **Shortest Paths & Delivery Routing (Graphs + Approximation):** Models the city road network as a weighted adjacency list (`CityGraph`), computes exact shortest road distances among active stops via **Dijkstra's Algorithm** ($O((V+E)\log V)$), constructs a closed delivery tour via **Nearest-Neighbor TSP Approximation** ($O(k^2)$), and refines the tour using **2-Opt local search** as a Phase 4 optimization.

---

## Project Structure

```text
DAA_Capstone/
├── main.py                                           # CLI entry point
├── data/
│   ├── sample_small.json                             # 6-node, 8-parcel trace dataset
│   └── sample_gurugram.json                          # 12-zone, 16-parcel Gurugram dispatch dataset
├── src/
│   ├── models.py                                     # Domain dataclasses
│   ├── sorting.py                                    # Merge Sort, Quick Sort, Insertion Sort
│   ├── knapsack.py                                   # 2D & 1D 0/1 Knapsack DP
│   ├── graph.py                                      # CityGraph, Dijkstra, NN TSP, 2-Opt
│   ├── planner.py                                    # End-to-end pipeline & report formatter
│   ├── benchmark.py                                  # Phase 4 scaling benchmark suite
│   └── visualizer.py                                 # Matplotlib visualization generator
├── tests/
│   └── test_courier_planner.py                       # 11 unit & integration tests
├── outputs/
│   ├── sample_small_packing_plan.png
│   ├── sample_small_route_map.png
│   ├── sample_gurugram_packing_plan.png
│   ├── sample_gurugram_route_map.png
│   ├── runtime_comparison.png
│   ├── trace_sample_small.txt
│   ├── trace_sample_gurugram.txt
│   ├── benchmark_results.json
│   └── benchmark_summary.csv
└── docs/
    ├── CAPSTONE_REPORT.md
    └── Mini_Courier_Planner_Report_Aman_Saklani.docx
```

---

## Quick Start & Execution Steps

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/Zenten068/DAA_Capstone.git
cd DAA_Capstone
pip install matplotlib
```

### 2. Run Unit & Integration Tests
```bash
python -m unittest discover -s tests -v
```

### 3. Run on Small Trace Dataset (with Charts & Execution Trace)
```bash
python main.py --dataset data/sample_small.json --save-charts --save-trace outputs/trace_sample_small.txt
```

### 4. Run on Gurugram Medium Dataset + Phase 4 Benchmarks
```bash
python main.py --dataset data/sample_gurugram.json --save-charts --save-trace outputs/trace_sample_gurugram.txt --benchmark
```

### CLI Options
- `--dataset <path>`: Path to scenario JSON file (`data/sample_small.json` or `data/sample_gurugram.json`).
- `--sort {merge,quick,insertion}`: Choose sorting algorithm (default: `merge`).
- `--priority-bonus`: Add urgency/priority tie-enhancement bonus in Knapsack scoring.
- `--no-dp-table`: Hide the DP table preview in console output.
- `--save-charts`: Save route map and knapsack packing PNG charts in `outputs/`.
- `--save-trace <path>`: Write the full text execution report to a file.
- `--benchmark`: Run Phase 4 scaling benchmarks and generate `outputs/runtime_comparison.png`.

---

## Sample Results Snapshot

| Scenario | Parcels Selected | Weight Used | Total Value | NN TSP Distance | 2-Opt Distance | Pipeline Runtime |
|---|---:|---:|---:|---:|---:|---:|
| `sample_small.json` | 3 / 8 | 15 / 15 kg (100.0%) | 179 | 28.00 km | 28.00 km | 0.3024 ms |
| `sample_gurugram.json` | 9 / 16 | 40 / 40 kg (100.0%) | 602 | 45.50 km | 40.60 km (-10.8%) | 1.0321 ms |

---

## Output Screenshots

### 1. Small Trace Dataset (`data/sample_small.json`)

**Optimal Packing Plan (0/1 Knapsack DP — 15/15 kg, Value = 179):**

![Small Dataset Packing Plan](outputs/sample_small_packing_plan.png)

**Planned Delivery Route (Dijkstra + Nearest-Neighbor TSP — 28.0 km):**

![Small Dataset Delivery Route](outputs/sample_small_route_map.png)

### 2. Gurugram Metro Dispatch (`data/sample_gurugram.json`)

**Optimal Packing Plan (0/1 Knapsack DP — 40/40 kg, Value = 602):**

![Gurugram Packing Plan](outputs/sample_gurugram_packing_plan.png)

**Planned Delivery Route (NN TSP = 45.5 km, 2-Opt = 40.6 km):**

![Gurugram Delivery Route](outputs/sample_gurugram_route_map.png)

### 3. Phase 4 Performance & Optimization Benchmarks

![Phase 4 Runtime and Route Quality Benchmarks](outputs/runtime_comparison.png)

### 4. Sample Console Trace (`outputs/trace_sample_small.txt`)

```text
[PHASE 2B] OPTIMAL PACKING PLAN (0/1 KNAPSACK DYNAMIC PROGRAMMING)
Selected Parcels : 3 / 8
Total Weight     : 15 / 15 kg (100.0% utilized)
Total Value      : 179
Loaded Manifest  :
  - P02 -> C (Badshahpur) | wt=6 kg | val=70 | deadline=4h | prio=4
  - P06 -> C (Badshahpur) | wt=2 kg | val=24 | deadline=5h | prio=2
  - P04 -> F (Golf Course Ext) | wt=7 kg | val=85 | deadline=6h | prio=3

[PHASE 3] ROUTE MAKER (DIJKSTRA SHORTEST PATHS + NEAREST-NEIGHBOR TSP)
Nearest-Neighbor TSP Tour:
  Stop Sequence  : D -> C -> F -> D
  Road Traversal : D -> A -> C -> F -> C -> A -> D
Total NN Route Distance   : 28.00 km
```

