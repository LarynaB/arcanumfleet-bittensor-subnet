"""Unit tests for tools/subnet_guard.py (Track 2: Tools & Infrastructure)."""

import unittest

from tools.subnet_guard import run_benchmark, run_stress_test


class TestSubnetGuard(unittest.TestCase):
    def test_stress_test_honest_dominates_all_adversaries(self) -> None:
        res = run_stress_test(rounds=60, seed=2026)
        self.assertTrue(res["honest_dominates"])
        self.assertGreater(res["honest_weight_margin"], 0.10)
        self.assertGreater(res["poisoned_challenges"], 10)

    def test_benchmark_returns_ordered_percentiles(self) -> None:
        res = run_benchmark(rounds=100, seed=9000)
        lat = res["latency_ms"]
        self.assertLessEqual(lat["p50"], lat["p95"])
        self.assertLessEqual(lat["p95"], lat["p99"])
        self.assertGreater(res["throughput_ops_per_sec"], 100.0)


if __name__ == "__main__":
    unittest.main()
