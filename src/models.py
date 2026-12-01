from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Parcel:
    parcel_id: str
    destination: str
    weight: int
    value: int
    deadline_hours: int
    priority: int
    description: str = ""

    def __post_init__(self) -> None:
        if self.weight <= 0:
            raise ValueError(f"Parcel {self.parcel_id}: weight must be positive, got {self.weight}")
        if self.value < 0:
            raise ValueError(f"Parcel {self.parcel_id}: value cannot be negative, got {self.value}")
        if self.deadline_hours <= 0:
            raise ValueError(f"Parcel {self.parcel_id}: deadline_hours must be positive")
        if not 1 <= self.priority <= 5:
            raise ValueError(f"Parcel {self.parcel_id}: priority must be in [1, 5]")


@dataclass
class DeliveryPoint:
    node_id: str
    name: str
    x: float
    y: float


@dataclass
class PackingResult:
    capacity: int
    total_weight: int
    total_value: int
    selected_parcels: List[Parcel]
    deferred_parcels: List[Parcel]
    dp_table: List[List[int]] = field(default_factory=list)
    runtime_ms: float = 0.0

    @property
    def utilization_pct(self) -> float:
        return (self.total_weight / self.capacity * 100.0) if self.capacity > 0 else 0.0


@dataclass
class RouteLeg:
    from_stop: str
    to_stop: str
    distance: float
    shortest_path_nodes: List[str]


@dataclass
class RoutePlan:
    depot: str
    stops_to_visit: List[str]
    tour_sequence: List[str]
    expanded_road_path: List[str]
    legs: List[RouteLeg]
    total_distance: float
    dijkstra_runtime_ms: float = 0.0
    tsp_runtime_ms: float = 0.0
    optimized_tour_sequence: List[str] = field(default_factory=list)
    optimized_distance: float = 0.0
    two_opt_runtime_ms: float = 0.0


@dataclass
class PlannerReport:
    scenario_name: str
    depot: str
    vehicle_capacity: int
    sorted_parcels: List[Parcel]
    sorting_algorithm: str
    sorting_runtime_ms: float
    packing_result: PackingResult
    route_plan: RoutePlan
    shortest_distance_matrix: Dict[str, Dict[str, float]]
    total_pipeline_ms: float
