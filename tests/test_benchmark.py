"""Memastikan benchmark nyata, bukan angka buatan."""
from stockwise_core.benchmark import COMPLETED, SKIPPED, TIMEOUT, BenchmarkConfig, run_benchmark
from stockwise_core.validation import benchmark_integrity_check


def test_integrity_check():
    r = benchmark_integrity_check()
    assert r["completed_have_positive_times"]
    assert r["skipped_have_no_times"]
    assert r["identical_inputs"]
    assert r["results_match"]


def test_status_flow_timeout_then_skipped():
    pool_w = [1, 2, 3, 2, 1]
    pool_v = [100, 300, 500, 250, 120]
    cfg = BenchmarkConfig(capacity=60, repetitions=1, recursive_timeout=0.05, recursive_max_n=35)
    df = run_benchmark(pool_w, pool_v, sizes=[5, 28, 30, 40], config=cfg)
    rec = df[df.algorithm == "recursive"].set_index("n")["status"]
    assert rec[5] == COMPLETED
    assert rec[28] == TIMEOUT
    assert rec[30] == SKIPPED and rec[40] == SKIPPED   # tidak dipaksakan setelah timeout
    assert (df[df.algorithm == "iterative"]["status"] == COMPLETED).all()
    # TIMEOUT/SKIPPED tidak punya rata-rata waktu
    assert df[df.status != COMPLETED]["avg_time_s"].isna().all()


def test_iterative_skipped_when_table_too_large():
    cfg = BenchmarkConfig(capacity=100, repetitions=1, iterative_max_cells=10_000)
    df = run_benchmark([1, 2], [5, 6], sizes=[10, 1000], config=cfg)
    it = df[df.algorithm == "iterative"].set_index("n")["status"]
    assert it[10] == COMPLETED and it[1000] == SKIPPED


def test_single_algorithm_and_comparison_table():
    from stockwise_core.benchmark import comparison_table
    cfg = BenchmarkConfig(capacity=20, repetitions=1)
    only_it = run_benchmark([1, 2, 3], [5, 6, 7], sizes=[5, 10], config=cfg, algorithms=("iterative",))
    assert set(only_it["algorithm"]) == {"iterative"}
    both = run_benchmark([1, 2, 3], [5, 6, 7], sizes=[10, 5, 5], config=cfg)
    t = comparison_table(both)
    assert t["Input size (n)"].tolist() == [5, 10]
    assert (t["Profit sama"] == "✔").all()
    assert comparison_table(only_it)["Running time Rekursif"].eq("tidak dipilih").all()
