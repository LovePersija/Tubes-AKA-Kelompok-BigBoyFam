"""
Benchmark dari terminal (tanpa UI), hasil disimpan ke results/benchmark_results.csv.

Contoh:
    python benchmark_cli.py
    python benchmark_cli.py --csv path/amazon_products.csv --categories path/amazon_categories.csv --nrows 200000   # sampel acak
    python benchmark_cli.py --sizes 1 10 20 30 --reps 5 --timeout 10
"""
import argparse
from pathlib import Path

from stockwise_core import data as D
from stockwise_core.benchmark import DEFAULT_SIZES, BenchmarkConfig, environment_info, run_benchmark


def main():
    p = argparse.ArgumentParser(description="StockWise benchmark (0/1 Knapsack: DP vs Brute Force)")
    p.add_argument("--csv", help="amazon_products.csv (default: data bawaan di folder data/)")
    p.add_argument("--categories", help="amazon_categories.csv (opsional)")
    p.add_argument("--nrows", type=int, default=None)
    p.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES)
    p.add_argument("--capacity", type=int, default=100)
    p.add_argument("--margin", type=float, default=25.0)
    p.add_argument("--reps", type=int, default=3)
    p.add_argument("--timeout", type=float, default=5.0, help="timeout rekursif (detik)")
    p.add_argument("--rec-max-n", type=int, default=30)
    p.add_argument("--out", default="results/benchmark_results.csv")
    a = p.parse_args()

    if a.csv:
        cats = D.read_csv(a.categories) if a.categories else (D.read_csv(D.CATEGORIES) if D.CATEGORIES.exists() else None)
        df = D.normalize(D.sample_rows(D.read_csv(a.csv), a.nrows), cats)
    else:
        df = D.load_sample()
    df, _ = D.clean(df)
    df = D.add_profit(D.apply_weights(df), a.margin)
    cfg = BenchmarkConfig(capacity=a.capacity, repetitions=a.reps, recursive_timeout=a.timeout,
                          recursive_max_n=a.rec_max_n)
    print("Lingkungan:", environment_info())
    res = run_benchmark(df["display_weight"].tolist(), df["est_profit_cents"].tolist(), a.sizes, cfg,
                        progress=lambda f, m: print(f"  [{f * 100:5.1f}%] {m}", flush=True))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(out, index=False)
    cols = ["n", "algorithm", "status", "repetitions_done", "avg_time_s", "operations", "max_value", "optimal_match"]
    print(res[cols].to_string(index=False))
    print(f"\nTersimpan: {out}")


if __name__ == "__main__":
    main()
