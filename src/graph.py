from __future__ import annotations

import heapq
import math
import time
from typing import Dict, Iterable, List, Optional, Tuple

from .models import DeliveryPoint, RouteLeg, RoutePlan


class CityGraph:
    def __init__(self, directed: bool = False) -> None:
        self.directed = directed
        self.nodes: Dict[str, DeliveryPoint] = {}
        self.adjacency: Dict[str, List[Tuple[str, float]]] = {}

    def add_node(self, point: DeliveryPoint) -> None:
        self.nodes[point.node_id] = point
        if point.node_id not in self.adjacency:
            self.adjacency[point.node_id] = []

    def add_edge(self, u: str, v: str, weight: float) -> None:
        if weight < 0:
            raise ValueError(f"Dijkstra requires non-negative edge weights; got {weight} for ({u}, {v})")
        if u not in self.nodes or v not in self.nodes:
            raise KeyError(f"Both endpoints {u!r} and {v!r} must be added before adding an edge.")
        self.adjacency[u].append((v, float(weight)))
        if not self.directed and u != v:
            self.adjacency[v].append((u, float(weight)))

    @property
    def num_vertices(self) -> int:
        return len(self.nodes)

    @property
    def num_edges(self) -> int:
        total = sum(len(neighbors) for neighbors in self.adjacency.values())
        return total if self.directed else total // 2

    def dijkstra(self, source: str) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
        if source not in self.nodes:
            raise KeyError(f"Source node {source!r} does not exist in graph.")

        dist: Dict[str, float] = {node_id: math.inf for node_id in self.nodes}
        prev: Dict[str, Optional[str]] = {node_id: None for node_id in self.nodes}
        dist[source] = 0.0

        pq: List[Tuple[float, str]] = [(0.0, source)]
        visited: set[str] = set()

        while pq:
            current_dist, u = heapq.heappop(pq)
            if u in visited:
                continue
            visited.add(u)

            if current_dist > dist[u]:
                continue

            for v, weight in self.adjacency[u]:
                if v in visited:
                    continue
                new_dist = current_dist + weight
                if new_dist < dist[v]:
                    dist[v] = new_dist
                    prev[v] = u
                    heapq.heappush(pq, (new_dist, v))

        return dist, prev

    @staticmethod
    def reconstruct_path(prev: Dict[str, Optional[str]], source: str, target: str) -> List[str]:
        if source == target:
            return [source]
        path: List[str] = []
        curr: Optional[str] = target
        while curr is not None:
            path.append(curr)
            if curr == source:
                break
            curr = prev[curr]
        path.reverse()
        if not path or path[0] != source:
            raise ValueError(f"No path exists from {source!r} to {target!r}.")
        return path

    def compute_shortest_path_lookup(
        self,
        required_nodes: Iterable[str],
    ) -> Tuple[Dict[str, Dict[str, float]], Dict[Tuple[str, str], List[str]]]:
        unique_nodes = list(dict.fromkeys(required_nodes))
        dist_matrix: Dict[str, Dict[str, float]] = {}
        path_lookup: Dict[Tuple[str, str], List[str]] = {}

        for u in unique_nodes:
            dists, prev = self.dijkstra(u)
            dist_matrix[u] = {}
            for v in unique_nodes:
                if math.isinf(dists[v]):
                    raise ValueError(f"Delivery stop {v!r} is unreachable from {u!r}.")
                dist_matrix[u][v] = dists[v]
                path_lookup[(u, v)] = self.reconstruct_path(prev, u, v)

        return dist_matrix, path_lookup


def nearest_neighbor_tsp(
    depot: str,
    stops: List[str],
    dist_matrix: Dict[str, Dict[str, float]],
) -> List[str]:
    unvisited = [s for s in dict.fromkeys(stops) if s != depot]
    tour = [depot]
    current = depot

    while unvisited:
        next_stop = min(unvisited, key=lambda s: (dist_matrix[current][s], s))
        tour.append(next_stop)
        unvisited.remove(next_stop)
        current = next_stop

    tour.append(depot)
    return tour


def tour_distance(tour: List[str], dist_matrix: Dict[str, Dict[str, float]]) -> float:
    if len(tour) < 2:
        return 0.0
    return sum(dist_matrix[tour[i]][tour[i + 1]] for i in range(len(tour) - 1))


def two_opt_improve(
    tour: List[str],
    dist_matrix: Dict[str, Dict[str, float]],
) -> List[str]:
    best = list(tour)
    n = len(best)
    if n <= 4:
        return best

    improved = True
    while improved:
        improved = False
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                a, b = best[i - 1], best[i]
                c, d = best[j], best[j + 1]
                current_edges = dist_matrix[a][b] + dist_matrix[c][d]
                swapped_edges = dist_matrix[a][c] + dist_matrix[b][d]
                if swapped_edges + 1e-9 < current_edges:
                    best[i : j + 1] = reversed(best[i : j + 1])
                    improved = True
    return best


def plan_delivery_route(graph: CityGraph, depot: str, stops: List[str]) -> Tuple[RoutePlan, Dict[str, Dict[str, float]]]:
    unique_stops = [s for s in dict.fromkeys(stops) if s != depot]
    required_nodes = [depot] + unique_stops

    t0 = time.perf_counter()
    dist_matrix, path_lookup = graph.compute_shortest_path_lookup(required_nodes)
    dijkstra_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    tour = nearest_neighbor_tsp(depot, unique_stops, dist_matrix)
    tsp_ms = (time.perf_counter() - t1) * 1000.0

    t2 = time.perf_counter()
    opt_tour = two_opt_improve(tour, dist_matrix)
    two_opt_ms = (time.perf_counter() - t2) * 1000.0

    legs: List[RouteLeg] = []
    expanded_path: List[str] = [depot] if tour else []

    for i in range(len(tour) - 1):
        u, v = tour[i], tour[i + 1]
        leg_nodes = path_lookup[(u, v)]
        legs.append(
            RouteLeg(
                from_stop=u,
                to_stop=v,
                distance=dist_matrix[u][v],
                shortest_path_nodes=leg_nodes,
            )
        )
        expanded_path.extend(leg_nodes[1:])

    plan = RoutePlan(
        depot=depot,
        stops_to_visit=unique_stops,
        tour_sequence=tour,
        expanded_road_path=expanded_path,
        legs=legs,
        total_distance=tour_distance(tour, dist_matrix),
        dijkstra_runtime_ms=dijkstra_ms,
        tsp_runtime_ms=tsp_ms,
        optimized_tour_sequence=opt_tour,
        optimized_distance=tour_distance(opt_tour, dist_matrix),
        two_opt_runtime_ms=two_opt_ms,
    )
    return plan, dist_matrix
