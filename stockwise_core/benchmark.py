"""
Benchmark NYATA untuk kedua algoritma.

- Waktu diukur dengan time.perf_counter() pada eksekusi algoritma sungguhan.
- Setiap ukuran diulang beberapa kali (repetitions) lalu dirata-rata.
- Rekursif diberi timeout; ukuran yang terlalu besar diberi status SKIPPED
  (tidak dijalankan sama sekali, waktunya dikosongkan — TIDAK diisi angka buatan).
- Kedua algoritma menerima instance (weights, values, capacity) yang identik;
  fingerprint SHA-256 instance dicatat untuk membuktikannya.
"""
from __future__ import annotations

import hashlib
import math
import platform
import statistics
import time
from dataclasses import asdict, dataclass
from typing import Callable, Optional, Sequence

import numpy as np
import pandas as pd

from .knapsack import AlgorithmTimeout, knapsack_dp, knapsack_recursive

DEFAULT_SIZES = [1, 10, 20, 30, 40, 50, 100, 200, 500, 1000, 10000, 100000]

COMPLETED, TIMEOUT, SKIPPED = "COMPLETED", "TIMEOUT", "SKIPPED"


@dataclass
class BenchmarkConfig:
    capacity: int = 100
    repetitions: int = 3
    recursive_timeout: float = 5.0        # detik per eksekusi
    recursive_max_n: int = 30             # n di atas ini -> SKIPPED (tidak dipaksakan)
    iterative_timeout: float = 120.0
    iterative_max_cells: int = 15_000_000  # batas n*(W+1) agar memori tabel O(n.W) aman
    seed: int = 42


def instance_fingerprint(weights: Sequence[int], values: Sequence[int], capacity: int) -> str:
    h = hashlib.sha256()
    h.update(np.asarray(weights, dtype=np.int64).tobytes())
    h.update(b"|")
    h.update(np.asarray(values, dtype=np.int64).tobytes())
    h.update(b"|")
    h.update(str(int(capacity)).encode())
    return h.hexdigest()[:16]


def make_instance(pool_weights: Sequence[int], pool_values: Sequence[int], n: int, seed: int):
    """Ambil n produk dari pool dataset (deterministik). Jika n > ukuran pool,
    pengambilan dengan pengembalian (with replacement)."""
    pool_w = np.asarray(pool_weights, dtype=np.int64)
    pool_v = np.asarray(pool_values, dtype=np.int64)
    if len(pool_w) == 0:
        raise ValueError("Pool produk kosong.")
    rng = np.random.default_rng(seed + n)
    replace = n > len(pool_w)
    idx = rng.choice(len(pool_w), size=n, replace=replace)
    return [int(x) for x in pool_w[idx]], [int(x) for x in pool_v[idx]], replace


def theoretical_ops(algorithm: str, n: int, capacity: int) -> float:
    if algorithm == "iterative":
        return float(n) * (capacity + 1)
    return float(2 ** (n + 1) - 1) if n < 1000 else math.inf


def _measure(fn: Callable, weights, values, capacity, reps: int, timeout: float) -> dict:
    times, ops, max_value = [], None, None
    for _ in range(reps):
        t0 = time.perf_counter()
        try:
            res = fn(weights, values, capacity, deadline=t0 + timeout)
        except AlgorithmTimeout as exc:
            return {
                "status": TIMEOUT,
                "times": times,
                "operations": exc.operations,
                "max_value": None,
                "note": f"Dihentikan setelah {exc.elapsed:.2f}s (> timeout {timeout:g}s); "
                        f"{exc.operations:,} operasi sempat dijalankan.",
            }
        times.append(time.perf_counter() - t0)
        ops, max_value = res.operations, res.max_value
    return {"status": COMPLETED, "times": times, "operations": ops, "max_value": max_value, "note": ""}


def run_benchmark(
    pool_weights: Sequence[int],
    pool_values: Sequence[int],
    sizes: Sequence[int] = DEFAULT_SIZES,
    config: BenchmarkConfig = BenchmarkConfig(),
    progress: Optional[Callable[[float, str], None]] = None,
    algorithms: Sequence[str] = ("iterative", "recursive"),
) -> pd.DataFrame:
    rows = []
    recursive_timed_out_at: Optional[int] = None
    iterative_timed_out_at: Optional[int] = None
    algos = [(a, f) for a, f in (("iterative", knapsack_dp), ("recursive", knapsack_recursive)) if a in algorithms]
    if not algos:
        raise ValueError("Pilih minimal satu algoritma.")
    total = len(sizes) * len(algos)
    step = 0
    for n in sorted(set(int(x) for x in sizes)):
        weights, values, replaced = make_instance(pool_weights, pool_values, n, config.seed)
        fp = instance_fingerprint(weights, values, config.capacity)
        for algo, fn in algos:
            step += 1
            if progress:
                progress(step / total, f"n = {n:,} • {algo}")
            row = {
                "n": n,
                "algorithm": algo,
                "capacity": config.capacity,
                "input_hash": fp,
                "sampled_with_replacement": replaced,
                "theoretical_ops": theoretical_ops(algo, n, config.capacity),
            }
            skip_reason = None
            if algo == "recursive":
                if recursive_timed_out_at is not None:
                    skip_reason = f"Tidak dijalankan: n={recursive_timed_out_at} sudah TIMEOUT."
                elif n > config.recursive_max_n:
                    skip_reason = f"Tidak dijalankan: n > batas aman rekursif ({config.recursive_max_n})."
                timeout = config.recursive_timeout
            else:
                cells = n * (config.capacity + 1)
                if iterative_timed_out_at is not None:
                    skip_reason = f"Tidak dijalankan: n={iterative_timed_out_at} sudah TIMEOUT."
                elif cells > config.iterative_max_cells:
                    skip_reason = (f"Tidak dijalankan: tabel {cells:,} sel > batas memori "
                                   f"{config.iterative_max_cells:,} sel.")
                timeout = config.iterative_timeout

            if skip_reason:
                row.update(status=SKIPPED, repetitions_done=0, avg_time_s=None, std_time_s=None,
                           min_time_s=None, max_time_s=None, operations=None, max_value=None,
                           note=skip_reason)
            else:
                m = _measure(fn, weights, values, config.capacity, config.repetitions, timeout)
                t = m["times"]
                row.update(
                    status=m["status"],
                    repetitions_done=len(t),
                    avg_time_s=statistics.fmean(t) if (t and m["status"] == COMPLETED) else None,
                    std_time_s=statistics.pstdev(t) if (len(t) > 1 and m["status"] == COMPLETED) else (0.0 if t and m["status"] == COMPLETED else None),
                    min_time_s=min(t) if (t and m["status"] == COMPLETED) else None,
                    max_time_s=max(t) if (t and m["status"] == COMPLETED) else None,
                    operations=m["operations"],
                    max_value=m["max_value"],
                    note=m["note"],
                )
                if m["status"] == TIMEOUT:
                    if algo == "recursive":
                        recursive_timed_out_at = n
                    else:
                        iterative_timed_out_at = n
            rows.append(row)

    df = pd.DataFrame(rows)
    # Cek kesamaan hasil optimal pada n di mana keduanya COMPLETED
    match = {}
    for n, g in df.groupby("n"):
        done = g[g["status"] == COMPLETED]
        match[n] = bool(done["max_value"].nunique() == 1) if len(done) == 2 else None
    df["optimal_match"] = df["n"].map(match)
    return df


def environment_info() -> dict:
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "machine": platform.machine(),
        "processor": platform.processor() or "n/a",
        "system": f"{platform.system()} {platform.release()}",
        "timer": "time.perf_counter()",
    }


def config_dict(config: BenchmarkConfig) -> dict:
    return asdict(config)


def comparison_table(df: pd.DataFrame) -> pd.DataFrame:
    """Tabel perbandingan running time berdampingan: satu baris per input size n."""
    def cell(row):
        if row is None:
            return "tidak dipilih"
        if row["status"] == COMPLETED:
            t = row["avg_time_s"]
            return f"{t * 1e6:,.1f} µs" if t < 1e-3 else (f"{t * 1e3:,.2f} ms" if t < 1 else f"{t:,.3f} s")
        return row["status"]
    out = []
    for n, g in df.groupby("n"):
        rows = {r["algorithm"]: r for r in g.to_dict("records")}
        it, rc = rows.get("iterative"), rows.get("recursive")
        ratio = "–"
        if it and rc and it["status"] == rc["status"] == COMPLETED and it["avg_time_s"]:
            ratio = f"{rc['avg_time_s'] / it['avg_time_s']:,.1f}×"
        match = g["optimal_match"].iloc[0]
        out.append({"Input size (n)": n, "Running time Iteratif": cell(it), "Running time Rekursif": cell(rc),
                    "Rekursif / Iteratif": ratio,
                    "Profit sama": "–" if match is None or pd.isna(match) else ("✔" if match else "✘")})
    return pd.DataFrame(out)
