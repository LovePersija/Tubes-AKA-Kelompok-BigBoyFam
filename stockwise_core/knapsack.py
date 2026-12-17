"""
Implementasi 0/1 Knapsack untuk StockWise.

Dua algoritma menyelesaikan PERMASALAHAN YANG SAMA:

    Diberikan n produk, produk ke-i memiliki berat display w_i (bilangan bulat > 0)
    dan estimasi keuntungan v_i (bilangan bulat, dalam sen), serta kapasitas
    gudang display W. Pilih subset produk (tiap produk maksimal 1 kali) sehingga
    total berat <= W dan total estimasi keuntungan maksimum.

A. ITERATIF  : Dynamic Programming Bottom-Up  -> Waktu O(n.W), Ruang O(n.W)
B. REKURSIF  : Brute Force tanpa memoization -> Waktu O(2^n),  Ruang O(n)

Nilai keuntungan disimpan dalam satuan sen (integer) agar perbandingan hasil
kedua algoritma eksak (tidak terpengaruh pembulatan floating point).
"""
from __future__ import annotations

import sys
import time
from array import array
from dataclasses import dataclass, field
from typing import Optional, Sequence


class AlgorithmTimeout(Exception):
    """Dilempar ketika algoritma melewati batas waktu (deadline)."""

    def __init__(self, operations: int, elapsed: float):
        super().__init__(f"Timeout setelah {elapsed:.3f}s ({operations:,} operasi)")
        self.operations = operations
        self.elapsed = elapsed


@dataclass
class KnapsackResult:
    algorithm: str
    max_value: int                 # total estimasi keuntungan (sen)
    selected: list[int]            # indeks item terpilih (urut naik, unik)
    total_weight: int
    capacity: int
    n_items: int
    operations: int                # iteratif: sel DP yang diproses; rekursif: jumlah pemanggilan fungsi
    elapsed: float                 # detik, diukur dengan time.perf_counter()
    dp_table: Optional[list[list[int]]] = field(default=None, repr=False)

    @property
    def remaining_capacity(self) -> int:
        return self.capacity - self.total_weight

    @property
    def utilization(self) -> float:
        return 0.0 if self.capacity == 0 else self.total_weight / self.capacity


def validate_inputs(weights: Sequence[int], values: Sequence[int], capacity: int) -> None:
    if len(weights) != len(values):
        raise ValueError("Panjang weights dan values harus sama.")
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError("Kapasitas harus bilangan bulat >= 0.")
    for i, (w, v) in enumerate(zip(weights, values)):
        if not isinstance(w, int) or isinstance(w, bool) or w <= 0:
            raise ValueError(f"Berat item ke-{i} harus bilangan bulat > 0 (diterima: {w!r}).")
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise ValueError(f"Nilai item ke-{i} harus bilangan bulat >= 0 (diterima: {v!r}).")


# ---------------------------------------------------------------------------
# A. ITERATIF — Dynamic Programming Bottom-Up
# ---------------------------------------------------------------------------
def knapsack_dp(
    weights: Sequence[int],
    values: Sequence[int],
    capacity: int,
    deadline: Optional[float] = None,
    keep_table: bool = False,
) -> KnapsackResult:
    """
    dp[i][w] = keuntungan maksimum memakai i item pertama dengan kapasitas w.

        dp[0][w] = 0
        dp[i][w] = dp[i-1][w]                                   jika w_i > w
                 = max(dp[i-1][w], dp[i-1][w - w_i] + v_i)      jika w_i <= w

    Seluruh tabel (n+1) x (W+1) disimpan -> ruang O(n.W), lalu dipakai untuk
    backtracking guna menemukan produk yang dipilih.
    """
    validate_inputs(weights, values, capacity)
    weights = list(weights)
    values = list(values)
    n, W = len(weights), capacity

    start = time.perf_counter()
    dp: list[array] = [array("q", [0]) * (W + 1)]
    operations = 0
    for i in range(1, n + 1):
        wi, vi = weights[i - 1], values[i - 1]
        prev = dp[i - 1]
        row = array("q", prev)                 # kasus "item i tidak diambil" untuk semua w
        for w in range(wi, W + 1):             # kasus "item i diambil" hanya bila muat
            cand = prev[w - wi] + vi
            if cand > row[w]:
                row[w] = cand
        dp.append(row)
        operations += W + 1                    # (W+1) sel tabel diisi pada baris ini
        if deadline is not None and (i & 63) == 0 and time.perf_counter() > deadline:
            raise AlgorithmTimeout(operations, time.perf_counter() - start)

    # Backtracking dari dp[n][W]
    selected: list[int] = []
    w = W
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            selected.append(i - 1)
            w -= weights[i - 1]
    selected.reverse()
    elapsed = time.perf_counter() - start

    return KnapsackResult(
        algorithm="Iteratif (DP Bottom-Up)",
        max_value=int(dp[n][W]),
        selected=selected,
        total_weight=sum(weights[i] for i in selected),
        capacity=W,
        n_items=n,
        operations=operations,
        elapsed=elapsed,
        dp_table=[list(r) for r in dp] if keep_table else None,
    )


# ---------------------------------------------------------------------------
# B. REKURSIF — Brute Force tanpa memoization
# ---------------------------------------------------------------------------
def knapsack_recursive(
    weights: Sequence[int],
    values: Sequence[int],
    capacity: int,
    deadline: Optional[float] = None,
) -> KnapsackResult:
    """
    K(i, w) = 0                                             jika i == n
            = K(i+1, w)                                     jika w_i > w
            = max(K(i+1, w), v_i + K(i+1, w - w_i))         selainnya

    Setiap item menghasilkan dua cabang (ambil / tidak ambil) dan TIDAK ADA
    memoization, sehingga jumlah pemanggilan hingga 2^(n+1) - 1 -> O(2^n).
    Kedalaman rekursi maksimal n+1 -> ruang O(n). Himpunan item terpilih
    dikembalikan sebagai bitmask integer (n bit).
    """
    validate_inputs(weights, values, capacity)
    weights = list(weights)
    values = list(values)
    n = len(weights)
    calls = 0
    start = time.perf_counter()

    def solve(i: int, w: int) -> tuple[int, int]:
        nonlocal calls
        calls += 1
        if deadline is not None and (calls & 0x3FF) == 0 and time.perf_counter() > deadline:
            raise AlgorithmTimeout(calls, time.perf_counter() - start)
        if i == n:
            return 0, 0
        skip_value, skip_mask = solve(i + 1, w)               # cabang: tidak ambil item i
        if weights[i] <= w:
            take_value, take_mask = solve(i + 1, w - weights[i])  # cabang: ambil item i
            take_value += values[i]
            if take_value > skip_value:
                return take_value, take_mask | (1 << i)
        return skip_value, skip_mask

    old_limit = sys.getrecursionlimit()
    if n + 100 > old_limit:
        sys.setrecursionlimit(n + 100)
    try:
        best_value, best_mask = solve(0, capacity)
    finally:
        sys.setrecursionlimit(old_limit)
    elapsed = time.perf_counter() - start

    selected = [i for i in range(n) if (best_mask >> i) & 1]
    return KnapsackResult(
        algorithm="Rekursif (Brute Force)",
        max_value=int(best_value),
        selected=selected,
        total_weight=sum(weights[i] for i in selected),
        capacity=capacity,
        n_items=n,
        operations=calls,
        elapsed=elapsed,
    )


ALGORITHMS = {
    "iterative": knapsack_dp,
    "recursive": knapsack_recursive,
}


def verify_result(result: KnapsackResult, weights: Sequence[int], values: Sequence[int]) -> list[str]:
    """Kembalikan daftar pelanggaran (kosong = valid)."""
    problems = []
    sel = result.selected
    if len(sel) != len(set(sel)):
        problems.append("Ada produk yang dipilih lebih dari sekali.")
    if any(i < 0 or i >= len(weights) for i in sel):
        problems.append("Indeks produk di luar jangkauan.")
        return problems
    tw = sum(weights[i] for i in sel)
    tv = sum(values[i] for i in sel)
    if tw > result.capacity:
        problems.append(f"Kapasitas terlampaui ({tw} > {result.capacity}).")
    if tw != result.total_weight:
        problems.append("Total berat tidak konsisten.")
    if tv != result.max_value:
        problems.append("Total keuntungan tidak sesuai dengan produk terpilih.")
    return problems
