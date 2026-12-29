"""Arcanum SubnetGuard — Bittensor Track 2 Tools & Infrastructure CLI.

Local testing, anti-gaming stress-testing, and latency benchmarking framework
for Bittensor subnets (zero external deps, Python 3.9 typing).

Usage:
  python3 tools/subnet_guard.py stress-test --rounds 50
  python3 tools/subnet_guard.py benchmark --rounds 200
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from protocol import VerifyChallenge, VerifyResponse
from scoring import evaluate_ground_truth, generate_challenge, normalize_weights, score_response
from validator import honest_miner, lazy_always_allow_miner


def weight_copier_miner(challenge: VerifyChallenge, prev_honest: VerifyResponse, uid: int = 3) -> VerifyResponse:
    """Adversarial miner that replays the previous round's honest answer (stale copy)."""
    return VerifyResponse(
        challenge_id=challenge.challenge_id,
        valid=prev_honest.valid,
        errors=list(prev_honest.errors),
        verdict=prev_honest.verdict,
        latency_ms=12.0,
        miner_uid=uid,
    )


def random_guesser_miner(challenge: VerifyChallenge, rng: random.Random, uid: int = 4) -> VerifyResponse:
    """Adversarial miner that guesses randomly."""
    v = rng.choice([True, False])
    verdict = "ALLOW" if v else ("REJECT" if challenge.payload_type == "x402_requirement" else "SKIP")
    return VerifyResponse(
        challenge_id=challenge.challenge_id,
        valid=v,
        errors=[],
        verdict=verdict,
        latency_ms=8.0,
        miner_uid=uid,
    )


def run_stress_test(rounds: int = 50, seed: int = 2026) -> Dict[str, Any]:
    """Stress-test incentive mechanism against Honest, Lazy, Weight-Copier, and Random miners."""
    rng = random.Random(seed)
    totals: Dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
    poisoned_count = 0
    prev_honest = VerifyResponse(challenge_id="init", valid=True, errors=[], verdict="ALLOW", latency_ms=1.0, miner_uid=1)

    for i in range(rounds):
        ch = generate_challenge(seed + i)
        gt_valid, _, _ = evaluate_ground_truth(ch)
        if not gt_valid:
            poisoned_count += 1

        r_honest = honest_miner(ch, uid=1)
        r_lazy = lazy_always_allow_miner(ch, uid=2)
        r_copy = weight_copier_miner(ch, prev_honest=prev_honest, uid=3)
        r_rand = random_guesser_miner(ch, rng=rng, uid=4)
        prev_honest = r_honest

        totals[1] += score_response(ch, r_honest)
        totals[2] += score_response(ch, r_lazy)
        totals[3] += score_response(ch, r_copy)
        totals[4] += score_response(ch, r_rand)

    avgs = {uid: round(val / rounds, 4) for uid, val in totals.items()}
    weights = normalize_weights(avgs)
    honest_margin = round(weights[1] - max(weights[2], weights[3], weights[4]), 4)
    return {
        "tool": "Arcanum SubnetGuard",
        "command": "stress-test",
        "rounds": rounds,
        "poisoned_challenges": poisoned_count,
        "miners": {
            "1_honest": {"avg_score": avgs[1], "weight": weights[1]},
            "2_lazy_always_allow": {"avg_score": avgs[2], "weight": weights[2]},
            "3_weight_copier": {"avg_score": avgs[3], "weight": weights[3]},
            "4_random_guesser": {"avg_score": avgs[4], "weight": weights[4]},
        },
        "honest_dominates": weights[1] > max(weights[2], weights[3], weights[4]),
        "honest_weight_margin": honest_margin,
    }


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 4)


def run_benchmark(rounds: int = 200, seed: int = 9000) -> Dict[str, Any]:
    """Benchmark deterministic verifier latency (p50/p95/p99 ms) and throughput."""
    latencies: List[float] = []
    t_start = time.perf_counter()
    for i in range(rounds):
        ch = generate_challenge(seed + i)
        t0 = time.perf_counter()
        resp = honest_miner(ch, uid=1)
        _ = score_response(ch, resp)
        latencies.append((time.perf_counter() - t0) * 1000.0)
    total_s = max(1e-6, time.perf_counter() - t_start)
    latencies.sort()
    return {
        "tool": "Arcanum SubnetGuard",
        "command": "benchmark",
        "rounds": rounds,
        "throughput_ops_per_sec": round(rounds / total_s, 1),
        "latency_ms": {
            "p50": _percentile(latencies, 50),
            "p95": _percentile(latencies, 95),
            "p99": _percentile(latencies, 99),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Arcanum SubnetGuard — Bittensor Subnet Testing & Benchmark CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_st = sub.add_parser("stress-test", help="Stress-test incentive mechanism against adversarial miners")
    p_st.add_argument("--rounds", type=int, default=50)
    p_st.add_argument("--seed", type=int, default=2026)

    p_bm = sub.add_parser("benchmark", help="Benchmark verifier latency (p50/p95/p99) and throughput")
    p_bm.add_argument("--rounds", type=int, default=200)
    p_bm.add_argument("--seed", type=int, default=9000)

    args = parser.parse_args()
    if args.cmd == "stress-test":
        print(json.dumps(run_stress_test(rounds=args.rounds, seed=args.seed), indent=2))
    else:
        print(json.dumps(run_benchmark(rounds=args.rounds, seed=args.seed), indent=2))


if __name__ == "__main__":
    main()
