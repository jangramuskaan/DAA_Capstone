from __future__ import annotations

import random
from typing import Callable, List, TypeVar

from .models import Parcel

T = TypeVar("T")


def parcel_urgency_key(parcel: Parcel) -> tuple:
    density = parcel.value / parcel.weight
    return (parcel.deadline_hours, -parcel.priority, -density, parcel.parcel_id)


def merge_sort(items: List[T], key: Callable[[T], object] = lambda x: x) -> List[T]:
    n = len(items)
    if n <= 1:
        return list(items)

    mid = n // 2
    left = merge_sort(items[:mid], key=key)
    right = merge_sort(items[mid:], key=key)
    return _merge(left, right, key=key)


def _merge(left: List[T], right: List[T], key: Callable[[T], object]) -> List[T]:
    merged: List[T] = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    if i < len(left):
        merged.extend(left[i:])
    if j < len(right):
        merged.extend(right[j:])
    return merged


def quick_sort(items: List[T], key: Callable[[T], object] = lambda x: x) -> List[T]:
    arr = list(items)
    if len(arr) <= 1:
        return arr


    paired = [(key(item), idx, item) for idx, item in enumerate(arr)]
    _quicksort_inplace(paired, 0, len(paired) - 1)
    return [entry[2] for entry in paired]


def _quicksort_inplace(arr: List[tuple], low: int, high: int) -> None:
    if low >= high:
        return
    pivot_idx = random.randint(low, high)
    arr[pivot_idx], arr[high] = arr[high], arr[pivot_idx]
    pivot = arr[high]

    store = low
    for i in range(low, high):
        if arr[i] <= pivot:
            arr[i], arr[store] = arr[store], arr[i]
            store += 1
    arr[store], arr[high] = arr[high], arr[store]

    _quicksort_inplace(arr, low, store - 1)
    _quicksort_inplace(arr, store + 1, high)


def insertion_sort(items: List[T], key: Callable[[T], object] = lambda x: x) -> List[T]:
    arr = list(items)
    for i in range(1, len(arr)):
        current = arr[i]
        current_key = key(current)
        j = i - 1
        while j >= 0 and key(arr[j]) > current_key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = current
    return arr


def prioritize_parcels(parcels: List[Parcel], algorithm: str = "merge") -> List[Parcel]:
    algo = algorithm.lower().strip()
    if algo == "merge":
        return merge_sort(parcels, key=parcel_urgency_key)
    if algo == "quick":
        return quick_sort(parcels, key=parcel_urgency_key)
    if algo == "insertion":
        return insertion_sort(parcels, key=parcel_urgency_key)
    raise ValueError(f"Unsupported sorting algorithm: {algorithm!r}. Choose 'merge', 'quick', or 'insertion'.")
