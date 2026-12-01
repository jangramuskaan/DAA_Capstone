from __future__ import annotations

import time
from typing import List, Tuple

from .models import PackingResult, Parcel


def effective_parcel_score(parcel: Parcel, use_priority_bonus: bool = True) -> int:
    if not use_priority_bonus:
        return parcel.value

    urgency_bonus = parcel.priority * 2 + max(0, 12 - parcel.deadline_hours)
    return parcel.value + urgency_bonus


def knapsack_01_dp(
    parcels: List[Parcel],
    capacity: int,
    use_priority_bonus: bool = False,
) -> PackingResult:
    if capacity < 0:
        raise ValueError(f"Vehicle capacity cannot be negative, got {capacity}")

    start = time.perf_counter()
    n = len(parcels)

    if n == 0 or capacity == 0:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return PackingResult(
            capacity=capacity,
            total_weight=0,
            total_value=0,
            selected_parcels=[],
            deferred_parcels=list(parcels),
            dp_table=[[0] * (capacity + 1)],
            runtime_ms=elapsed_ms,
        )

    scores = [effective_parcel_score(p, use_priority_bonus=use_priority_bonus) for p in parcels]
    dp: List[List[int]] = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        wt = parcels[i - 1].weight
        val = scores[i - 1]
        prev_row = dp[i - 1]
        curr_row = dp[i]
        for w in range(1, capacity + 1):
            if wt <= w:
                include_val = val + prev_row[w - wt]
                exclude_val = prev_row[w]
                curr_row[w] = include_val if include_val > exclude_val else exclude_val
            else:
                curr_row[w] = prev_row[w]


    selected_indices: set[int] = set()
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            selected_indices.add(i - 1)
            w -= parcels[i - 1].weight

    selected_parcels = [parcels[i] for i in range(n) if i in selected_indices]
    deferred_parcels = [parcels[i] for i in range(n) if i not in selected_indices]

    total_weight = sum(p.weight for p in selected_parcels)
    total_value = sum(p.value for p in selected_parcels)
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    return PackingResult(
        capacity=capacity,
        total_weight=total_weight,
        total_value=total_value,
        selected_parcels=selected_parcels,
        deferred_parcels=deferred_parcels,
        dp_table=dp,
        runtime_ms=elapsed_ms,
    )


def knapsack_01_space_optimized(
    parcels: List[Parcel],
    capacity: int,
    use_priority_bonus: bool = False,
) -> Tuple[int, List[Parcel]]:
    if capacity < 0:
        raise ValueError(f"Vehicle capacity cannot be negative, got {capacity}")

    n = len(parcels)
    if n == 0 or capacity == 0:
        return 0, []

    dp = [0] * (capacity + 1)

    chosen_mask = [0] * (capacity + 1)

    for idx, parcel in enumerate(parcels):
        wt = parcel.weight
        val = effective_parcel_score(parcel, use_priority_bonus=use_priority_bonus)
        bit = 1 << idx

        for w in range(capacity, wt - 1, -1):
            candidate = dp[w - wt] + val
            if candidate > dp[w]:
                dp[w] = candidate
                chosen_mask[w] = chosen_mask[w - wt] | bit

    mask = chosen_mask[capacity]
    selected = [parcels[i] for i in range(n) if (mask >> i) & 1]
    return sum(p.value for p in selected), selected


def format_dp_table_preview(
    parcels: List[Parcel],
    dp_table: List[List[int]],
    max_cols: int = 16,
) -> str:
    if not dp_table:
        return "(DP table is empty)"

    total_cols = len(dp_table[0]) - 1
    if total_cols <= max_cols - 1:
        cols = list(range(total_cols + 1))
    else:
        step = max(1, total_cols // (max_cols - 1))
        cols = list(range(0, total_cols, step))
        if cols[-1] != total_cols:
            cols.append(total_cols)

    header = f"{'Item / Cap':<16} | " + " ".join(f"{c:>5}" for c in cols)
    sep = "-" * len(header)
    lines = [header, sep]

    for i, row in enumerate(dp_table):
        label = "0 (None)" if i == 0 else f"{i}:{parcels[i - 1].parcel_id}(w={parcels[i - 1].weight})"
        row_vals = " ".join(f"{row[c]:>5}" for c in cols)
        lines.append(f"{label:<16} | {row_vals}")

    return "\n".join(lines)
