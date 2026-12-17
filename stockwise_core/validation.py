"""Suite validasi yang dapat dijalankan dari aplikasi maupun pytest."""
from __future__ import annotations

import itertools
import random

import pandas as pd

from .benchmark import COMPLETED, SKIPPED, BenchmarkConfig, instance_fingerprint, run_benchmark
from .knapsack import knapsack_dp, knapsack_recursive, verify_result


def exhaustive_oracle(weights, values, capacity) -> int:
    """Oracle independen: enumerasi semua subset dengan itertools (bukan rekursi)."""
    best = 0
    n = len(weights)
    for r in range(n + 1):
        for combo in itertools.combinations(range(n), r):
            if sum(weights[i] for i in combo) <= capacity:
                best = max(best, sum(values[i] for i in combo))
    return best


def run_validation(cases: int = 300, max_n: int = 12, seed: int = 7) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    for case in range(cases):
        n = rng.randint(0, max_n)
        W = rng.randint(0, 40)
        weights = [rng.randint(1, 15) for _ in range(n)]
        values = [rng.randint(0, 5000) for _ in range(n)]
        fp_before = instance_fingerprint(weights, values, W)
        a = knapsack_dp(list(weights), list(values), W)
        b = knapsack_recursive(list(weights), list(values), W)
        fp_after = instance_fingerprint(weights, values, W)
        oracle = exhaustive_oracle(weights, values, W)
        rows.append({
            "case": case, "n": n, "W": W,
            "dp_profit": a.max_value, "rec_profit": b.max_value, "oracle": oracle,
            "profit_sama": a.max_value == b.max_value == oracle,
            "kapasitas_aman": a.total_weight <= W and b.total_weight <= W,
            "produk_unik": len(set(a.selected)) == len(a.selected) and len(set(b.selected)) == len(b.selected),
            "hasil_konsisten": not verify_result(a, weights, values) and not verify_result(b, weights, values),
            "input_identik": fp_before == fp_after,
        })
    return pd.DataFrame(rows)


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    checks = {
        "profit_sama": "Kedua algoritma menghasilkan keuntungan maksimum yang sama (dan = oracle itertools)",
        "kapasitas_aman": "Kapasitas tidak pernah terlampaui",
        "produk_unik": "Setiap produk hanya dipilih sekali",
        "hasil_konsisten": "Total profit & berat konsisten dengan produk terpilih",
        "input_identik": "Input untuk kedua algoritma identik dan tidak dimodifikasi",
    }
    return pd.DataFrame([{"Pengujian": text, "Lulus": int(df[c].sum()), "Total": len(df),
                          "Status": "PASS" if df[c].all() else "FAIL"} for c, text in checks.items()])


def benchmark_integrity_check(seed: int = 1) -> dict:
    """Memastikan benchmark tidak memuat angka buatan: waktu hanya ada untuk eksekusi
    COMPLETED, SKIPPED tidak punya waktu/operasi, dan input kedua algoritma identik."""
    rng = random.Random(seed)
    pool_w = [rng.randint(1, 10) for _ in range(50)]
    pool_v = [rng.randint(100, 9000) for _ in range(50)]
    cfg = BenchmarkConfig(capacity=30, repetitions=2, recursive_timeout=2.0, recursive_max_n=12)
    df = run_benchmark(pool_w, pool_v, sizes=[1, 5, 10, 20], config=cfg)
    done = df[df["status"] == COMPLETED]
    skipped = df[df["status"] == SKIPPED]
    return {
        "df": df,
        "completed_have_positive_times": bool((done["avg_time_s"] > 0).all() and (done["repetitions_done"] == cfg.repetitions).all()),
        "skipped_have_no_times": bool(skipped["avg_time_s"].isna().all() and skipped["operations"].isna().all()),
        "identical_inputs": bool(df.groupby("n")["input_hash"].nunique().eq(1).all()),
        "results_match": bool(df["optimal_match"].dropna().all()),
    }
