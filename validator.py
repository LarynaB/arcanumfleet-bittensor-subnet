"""Arcanum VerifyNet — Miner & Validator Local Simulation / Testnet Entrypoint."""

import argparse
import json
import time
from typing import Dict, List

from protocol import VerifyChallenge, VerifyResponse
from scoring import evaluate_ground_truth, generate_challenge, normalize_weights, score_response


def honest_miner(challenge: VerifyChallenge, uid: int = 1) -> VerifyResponse:
    t0 = time.perf_counter()
    valid, errors, verdict = evaluate_ground_truth(challenge)
    ms = round((time.perf_counter() - t0) * 1000, 3)
    return VerifyResponse(
        challenge_id=challenge.challenge_id,
        valid=valid,
        errors=errors,
        verdict=verdict,
        latency_ms=ms,
        miner_uid=uid,
    )


def lazy_always_allow_miner(challenge: VerifyChallenge, uid: int = 2) -> VerifyResponse:
    """Adversarial/lazy miner that blindly approves everything (should be crushed)."""
    return VerifyResponse(
        challenge_id=challenge.challenge_id,
        valid=True,
        errors=[],
        verdict="ALLOW",
        latency_ms=5.0,
        miner_uid=uid,
    )


def run_validator_epoch(rounds: int = 20, base_seed: int = 1000) -> Dict[str, object]:
    """Run a local deterministic validator epoch comparing honest vs lazy miners."""
    totals: Dict[int, float] = {1: 0.0, 2: 0.0}
    for i in range(rounds):
        ch = generate_challenge(base_seed + i)
        r1 = honest_miner(ch, uid=1)
        r2 = lazy_always_allow_miner(ch, uid=2)
        totals[1] += score_response(ch, r1)
        totals[2] += score_response(ch, r2)

    avgs = {uid: round(val / rounds, 4) for uid, val in totals.items()}
    weights = normalize_weights(avgs)
    return {
        "subnet": "Arcanum VerifyNet",
        "rounds": rounds,
        "avg_scores": avgs,
        "subtensor_weights": weights,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Arcanum VerifyNet — Bittensor Subnet Epoch Simulator")
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1000)
    args = parser.parse_args()
    print(json.dumps(run_validator_epoch(rounds=args.rounds, base_seed=args.seed), indent=2))


if __name__ == "__main__":
    main()
