# Capstone Assignment Report: Mini-Courier Planner

**University:** K.R. Mangalam University, Gurugram, Haryana  

**Course:** Design & Analysis of Algorithms (`ETCCDA302`) 

**Programme:** B.Tech CSE CyberSecurity 

**Faculty Name:** Vishwanil Suman

**Student Name:** Aman Saklani  

**Roll No:** 2501410042  

---

## Executive Summary

The **Mini-Courier Planner** is a Python-based algorithmic dispatch prototype designed to solve three coupled logistics challenges in a single courier trip:
1. **Which parcels are most urgent?** — Solved via **Merge Sort** ($O(n \log n)$ stable divide-and-conquer).
2. **Which parcels maximize trip value without exceeding vehicle capacity $W$?** — Solved via **0/1 Knapsack Dynamic Programming** ($O(nW)$).
3. **In what order should the courier visit the selected customer zones along the city road network?** — Solved via **Dijkstra's Shortest Path Algorithm** ($O((V+E)\log V)$) and **Nearest-Neighbor TSP Approximation** ($O(k^2)$), refined with **2-Opt local search**.

All 11 automated unit and integration tests pass in `0.009 s`, and end-to-end execution on the 12-zone, 16-parcel Gurugram scenario completes in `1.0321 ms`.

---

## Phase 1: Courier Problem Design and Planning (20 Marks)

### 1.1 Problem Formulation
A courier hub at depot node $s_0 \in V$ has a delivery vehicle with integer weight capacity $W > 0$ and $n$ pending parcels $P = \{p_1, p_2, \dots, p_n\}$. Each parcel $p_i$ has:
- `parcel_id`: Unique identifier
- `destination`: Target customer vertex $d_i \in V$
- `weight`: Positive integer weight $w_i \in \mathbb{Z}^+$ (kg)
- `value`: Non-negative delivery value/revenue $v_i \in \mathbb{Z}_{\ge 0}$
- `deadline_hours`: Hours remaining before SLA expiry
- `priority`: Urgency tier $1 \dots 5$ ($5$ = critical)

The city road network is modeled as a weighted undirected (or directed) graph $G = (V, E, \text{dist})$ with non-negative road segment lengths $\text{dist}(u, v) \ge 0$ represented using an **Adjacency List**.

### 1.2 Integrated System Architecture

```text
  [Scenario JSON: Graph + Parcels + Capacity W]
                       |
                       v
  +--------------------------------------------+
  | Stage 1: Parcel Prioritization (Sorting)   |
  | Merge Sort: O(n log n), stable             |
  | Key: (deadline, -priority, -density, id)   |
  +--------------------------------------------+
                       |
                       v
  +--------------------------------------------+
  | Stage 2: Box Filling (0/1 Knapsack DP)     |
  | 2D DP Table dp[i][w]: O(n*W) time & space  |
  | Output: Selected parcels + remaining cap   |
  +--------------------------------------------+
                       |
                       v
  +--------------------------------------------+
  | Stage 3: Route Maker (Dijkstra + NN TSP)   |
  | 3a. Dijkstra from {depot} U active_stops   |
  | 3b. Nearest-Neighbor TSP tour: O(k^2)      |
  | 3c. 2-Opt local search optimization        |
  +--------------------------------------------+
                       |
                       v
  [Packing Manifest + Road Path + Charts + Trace]
```

### 1.3 Algorithm Selection & Complexity Summary

| Pipeline Stage | Chosen Algorithm | Why Suitable | Time Complexity | Space Complexity |
|---|---|---|---|---|
| Parcel Sorting | **Merge Sort** | Guaranteed $O(n \log n)$ worst-case and **stable** (preserves order on equal deadlines/priorities) | $O(n \log n)$ | $O(n)$ |
| Package Selection | **0/1 Knapsack DP** | Exact optimum for indivisible parcels under integer capacity $W$ (greedy fails on 0/1 constraints) | $O(n \cdot W)$ | $O(n \cdot W)$ (2D) / $O(W)$ (1D) |
| Shortest Paths | **Dijkstra (Min-Heap)** | Exact shortest road paths on non-negative weighted graphs | $O(k \cdot (V + E)\log V)$ | $O(V)$ per run |
| Tour Ordering | **Nearest-Neighbor TSP** | Fast polynomial approximation for NP-hard TSP | $O(k^2)$ | $O(k)$ |
| Route Optimization | **2-Opt Local Search** | Eliminates crossing tour edges in $O(k^2)$ per pass | $O(k^2)$ / pass | $O(k)$ |

*(Here $n$ = total parcels, $W$ = vehicle capacity, $V$ = graph vertices, $E$ = graph edges, $k$ = number of unique active stops + depot.)*

---

## Phase 2: Package Prioritization and Box Filling (20 Marks)

### 2.1 Parcel Prioritization Logic (`src/sorting.py`)
Parcels are sorted using `merge_sort` with `parcel_urgency_key`:
```python
(parcel.deadline_hours, -parcel.priority, -(parcel.value / parcel.weight), parcel.parcel_id)
```
Why **Merge Sort** over Quick Sort or Insertion Sort?
- Insertion Sort degrades to $O(n^2)$ on reverse-ordered parcel queues (`165.936 ms` vs `11.497 ms` at $n=1000$ in Phase 4 benchmarks).
- Quick Sort has $O(n^2)$ worst-case behavior and is unstable.
- Merge Sort guarantees $O(n \log n)$ worst-case performance and preserves relative arrival order on ties.

### 2.2 0/1 Knapsack Formulation (`src/knapsack.py`)
Let `dp[i][w]` be the maximum total value achievable using the first `i` sorted parcels within capacity `w`:

$$\text{dp}[i][w] = \begin{cases} \text{dp}[i-1][w] & \text{if } w_i > w \\ \max\big(\text{dp}[i-1][w],\; v_i + \text{dp}[i-1][w - w_i]\big) & \text{if } w_i \le w \end{cases}$$

Exact backtracking walks from `dp[n][W]` up to `i = 1`: if `dp[i][w] != dp[i-1][w]`, parcel `i` was included and remaining capacity updates as `w = w - weight[i-1]`.

### 2.3 Evidence: Small Trace Dataset (`data/sample_small.json`, $W = 15$ kg)
Sorted Parcels:
1. `P01` (Dest `A`, 4 kg, Val 45, 2h, P5)
2. `P03` (Dest `B`, 3 kg, Val 30, 2h, P4)
3. `P05` (Dest `E`, 5 kg, Val 55, 3h, P5)
4. `P08` (Dest `E`, 3 kg, Val 38, 3h, P4)
5. `P02` (Dest `C`, 6 kg, Val 70, 4h, P4)
6. `P06` (Dest `C`, 2 kg, Val 24, 5h, P2)
7. `P04` (Dest `F`, 7 kg, Val 85, 6h, P3)
8. `P07` (Dest `B`, 4 kg, Val 42, 8h, P1)

**Observed DP Table (`dp[0..8][0..15]`):**
```text
Item / Cap       |     0     1     2     3     4     5     6     7     8     9    10    11    12    13    14    15
------------------------------------------------------------------------------------------------------------------
0 (None)         |     0     0     0     0     0     0     0     0     0     0     0     0     0     0     0     0
1:P01(w=4)       |     0     0     0     0    45    45    45    45    45    45    45    45    45    45    45    45
2:P03(w=3)       |     0     0     0    30    45    45    45    75    75    75    75    75    75    75    75    75
3:P05(w=5)       |     0     0     0    30    45    55    55    75    85   100   100   100   130   130   130   130
4:P08(w=3)       |     0     0     0    38    45    55    68    83    93   100   113   123   138   138   138   168
5:P02(w=6)       |     0     0     0    38    45    55    70    83    93   108   115   125   138   153   163   170
6:P06(w=2)       |     0     0    24    38    45    62    70    83    94   108   117   132   139   153   163   177
7:P04(w=7)       |     0     0    24    38    45    62    70    85    94   109   123   132   147   155   168   179
8:P07(w=4)       |     0     0    24    38    45    62    70    85    94   109   123   132   147   155   168   179
```

**Optimal Packing Result (`sample_small.json`):**
- **Selected Parcels:** `P02` (6 kg, val 70, `C`), `P06` (2 kg, val 24, `C`), `P04` (7 kg, val 85, `F`)
- **Total Weight:** `15 / 15 kg` (`100.0%` utilized)
- **Optimal Total Value:** `179`

### 2.4 Evidence: Gurugram Medium Dataset (`data/sample_gurugram.json`, $W = 40$ kg)
- **Selected Parcels (9 / 16):** `G01, G12, G04, G16, G07, G06, G09, G11, G14`
- **Total Weight:** `40 / 40 kg` (`100.0%` utilized)
- **Optimal Total Value:** `602`
- **Active Delivery Stops:** `Z8, Z6, Z4, Z5, Z9, Z7, Z11`

![Gurugram Packing Plan](../outputs/sample_gurugram_packing_plan.png)

---

## Phase 3: Route Maker and Graph Processing (20 Marks)

### 3.1 Graph Representation & Dijkstra's Algorithm (`src/graph.py`)
`CityGraph` stores vertices in `self.nodes` and weighted edges in an adjacency list `self.adjacency[u] = [(v, weight), ...]`.  
For each required node in `{depot} ∪ active_stops`, Dijkstra's algorithm runs using Python's binary min-heap (`heapq`) to compute:
- Shortest distance matrix `dist_matrix[u][v]`
- Predecessor links `prev[v]` to reconstruct the exact road path (`D -> A -> C` rather than assuming a direct edge).

### 3.2 Small Trace Output (`sample_small.json`)
Active Stops: `C` (Badshahpur), `F` (Golf Course Ext) from Depot `D` (KRMU Central Depot):

| From \ To | D | C | F |
|---|---:|---:|---:|
| **D** | 0.0 | 10.0 | 14.0 |
| **C** | 10.0 | 0.0 | 4.0 |
| **F** | 14.0 | 4.0 | 0.0 |

- **Nearest-Neighbor Tour:** `D -> C -> F -> D` (**28.00 km**)
- **Expanded Road Path:** `D -> A -> C -> F -> C -> A -> D`

### 3.3 Gurugram Medium Output (`sample_gurugram.json`)
Active Stops (7 zones): `Z8, Z6, Z4, Z5, Z9, Z7, Z11` from Depot `DEP` (Sohna Road Hub).

- **Nearest-Neighbor TSP Tour:** `DEP -> Z11 -> Z4 -> Z5 -> Z6 -> Z7 -> Z9 -> Z8 -> DEP` (**45.50 km**)
  - Leg 1: `DEP -> Z11` (`4.5 km`)
  - Leg 2: `Z11 -> Z4` (`3.8 km`)
  - Leg 3: `Z4 -> Z5` (`4.4 km`)
  - Leg 4: `Z5 -> Z6` (`4.1 km`)
  - Leg 5: `Z6 -> Z7` (`3.1 km`)
  - Leg 6: `Z7 -> Z9` (`3.2 km`)
  - Leg 7: `Z9 -> Z8` (`4.0 km`)
  - Leg 8: `Z8 -> DEP` (`18.4 km` via `Z8 -> Z7 -> Z6 -> Z2 -> Z1 -> DEP`)
- **2-Opt Refined Tour:** `DEP -> Z11 -> Z4 -> Z5 -> Z8 -> Z9 -> Z7 -> Z6 -> DEP` (**40.60 km** — saves **4.90 km / 10.8%** in `0.1018 ms`).

![Gurugram Delivery Route Map](../outputs/sample_gurugram_route_map.png)

---

## Phase 4: Performance Testing and Optimization (20 Marks)

### 4.1 Correctness Verification
All 11 test cases in `tests/test_courier_planner.py` passed (`Ran 11 tests in 0.009s — OK`), including:
- Exhaustive brute-force verification of 0/1 Knapsack across all $2^n$ subsets
- Equivalence between 2D DP and 1D space-optimized DP
- Stability verification of Merge Sort and edge cases (`n=0`, `n=1`)
- Dijkstra shortest-path correctness against indirect shorter paths
- Unreachable-node exception handling and 2-Opt monotonicity

### 4.2 Observed Benchmark Results (`outputs/benchmark_results.json`)

#### A. Sorting Runtime Scaling (ms)
| Parcels ($n$) | Merge Sort (ms) | Quick Sort (ms) | Insertion Sort (ms) |
|---:|---:|---:|---:|
| 50 | 0.273 | 0.169 | 0.270 |
| 150 | 1.095 | 0.506 | 3.380 |
| 300 | 4.750 | 1.625 | 14.888 |
| 600 | 6.521 | 3.659 | 61.208 |
| 1000 | 11.497 | 6.125 | 165.936 |

*Observation:* Insertion Sort grows quadratically ($O(n^2)$), reaching `165.936 ms` at $n=1000$ (~14.4× slower than Merge Sort).

#### B. 0/1 Knapsack DP Scaling ($W = 250$)
| Parcels ($n$) | 2D DP Table (ms) | 1D Space-Optimized DP (ms) |
|---:|---:|---:|
| 20 | 1.313 | 1.538 |
| 50 | 3.493 | 3.658 |
| 100 | 5.522 | 5.848 |
| 200 | 12.748 | 9.556 |
| 300 | 19.142 | 15.211 |

*Observation:* Both run in $O(nW)$ linear-in-$n$ time for fixed $W$, while 1D DP reduces memory from $O(nW)$ to $O(W)$ and outperforms 2D DP at $n \ge 200$ due to better cache locality.

#### C. Graph Shortest-Path & TSP Approximation Scaling ($k = V/2$ stops)
| Vertices ($V$) | Dijkstra Matrix (ms) | Nearest-Neighbor TSP (ms) | 2-Opt Refinement (ms) | NN Tour (km) | 2-Opt Tour (km) | Improvement |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0.275 | 0.027 | 0.016 | 103.88 | 103.88 | 0.0% |
| 20 | 1.893 | 0.066 | 0.184 | 302.92 | 277.97 | **-8.2%** |
| 40 | 4.179 | 0.168 | 0.327 | 488.42 | 470.32 | **-3.7%** |
| 60 | 8.788 | 0.308 | 1.706 | 831.84 | 694.98 | **-16.5%** |
| 80 | 16.116 | 0.557 | 3.283 | 989.87 | 857.83 | **-13.3%** |

![Phase 4 Runtime and Route Quality Benchmarks](../outputs/runtime_comparison.png)

### 4.3 Future Optimization Recommendations
1. **1D Space-Optimized Knapsack:** Replace the $O(nW)$ table with $O(W)$ rolling state for large vehicle capacities (or scale weights by $\gcd$ to shrink $W$).
2. **Deadline-Constrained Knapsack / Multi-Trip Dispatch:** Currently, Knapsack maximizes total value; a priority-weighted objective or multi-trip loop ensures critical 2h-deadline parcels are never indefinitely deferred.
3. **Christofides / 2-Opt / Held-Karp Hybrid:** Use 2-Opt (already demonstrated to cut route lengths by up to **16.5%** in benchmarks) as standard post-processing on top of Nearest-Neighbor, or exact Held-Karp DP ($O(k^2 2^k)$) when active stops $k \le 12$.
4. **A\* Search for Euclidean Road Maps:** Add straight-line coordinate heuristics to Dijkstra to speed up single-pair queries on large city graphs.

---

