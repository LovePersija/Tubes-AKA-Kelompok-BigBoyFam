"""Validasi algoritma: jalankan dengan `pytest -q`."""
import random

import pytest

from stockwise_core import knapsack_dp, knapsack_recursive, verify_result
from stockwise_core.benchmark import instance_fingerprint
from stockwise_core.knapsack import AlgorithmTimeout
from stockwise_core.validation import exhaustive_oracle, run_validation, summarize


def test_known_example():
    w, v, W = [1, 3, 4, 5], [1, 4, 5, 7], 7
    a, b = knapsack_dp(w, v, W), knapsack_recursive(w, v, W)
    assert a.max_value == b.max_value == 9
    assert sorted(a.selected) == [1, 2]


@pytest.mark.parametrize("seed", range(5))
def test_both_algorithms_same_max_profit(seed):
    rng = random.Random(seed)
    for _ in range(80):
        n, W = rng.randint(0, 13), rng.randint(0, 50)
        w = [rng.randint(1, 20) for _ in range(n)]
        v = [rng.randint(0, 10_000) for _ in range(n)]
        a, b = knapsack_dp(w, v, W), knapsack_recursive(w, v, W)
        assert a.max_value == b.max_value == exhaustive_oracle(w, v, W)


def test_capacity_never_exceeded_and_unique_items():
    rng = random.Random(99)
    for _ in range(300):
        n, W = rng.randint(1, 14), rng.randint(0, 40)
        w = [rng.randint(1, 15) for _ in range(n)]
        v = [rng.randint(0, 999) for _ in range(n)]
        for res in (knapsack_dp(w, v, W), knapsack_recursive(w, v, W)):
            assert res.total_weight <= W
            assert len(res.selected) == len(set(res.selected))
            assert verify_result(res, w, v) == []


def test_inputs_identical_and_not_mutated():
    w, v, W = [3, 1, 4, 1, 5, 9, 2, 6], [30, 10, 40, 10, 50, 90, 20, 60], 15
    before = instance_fingerprint(w, v, W)
    knapsack_dp(w, v, W)
    knapsack_recursive(w, v, W)
    assert instance_fingerprint(w, v, W) == before


def test_edge_cases():
    assert knapsack_dp([], [], 10).max_value == 0
    assert knapsack_recursive([], [], 10).max_value == 0
    assert knapsack_dp([5], [7], 0).selected == []
    assert knapsack_recursive([5], [7], 4).selected == []
    assert knapsack_dp([5], [7], 5).selected == [0]


def test_invalid_inputs_rejected():
    with pytest.raises(ValueError):
        knapsack_dp([0], [1], 5)
    with pytest.raises(ValueError):
        knapsack_recursive([1], [1.5], 5)
    with pytest.raises(ValueError):
        knapsack_dp([1, 2], [1], 5)


def test_operation_counts_match_complexity():
    n, W = 12, 30
    w, v = [W + 1] * n, [1] * n           # tidak ada yang muat -> rekursi linear
    assert knapsack_recursive(w, v, W).operations == n + 1
    w = [1] * n                            # semua muat -> pohon penuh 2^(n+1)-1
    assert knapsack_recursive(w, v, W).operations == 2 ** (n + 1) - 1
    assert knapsack_dp(w, v, W).operations == n * (W + 1)


def test_recursive_timeout_raises():
    w = [1] * 40
    with pytest.raises(AlgorithmTimeout):
        import time
        knapsack_recursive(w, list(range(40)), 40, deadline=time.perf_counter() + 0.05)


def test_validation_suite_all_pass():
    s = summarize(run_validation(cases=150))
    assert (s["Status"] == "PASS").all()
