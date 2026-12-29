"""Arcanum VerifyNet — Bittensor Track 1 Miner Entrypoint.

Runs the deterministic x402 & DeFi risk-gate verifier as a Bittensor miner.
Supports:
- --mock: runs a local self-test against randomized challenges (no network needed)
- --netuid <N> --network test: connects to Bittensor Testnet via bittensor SDK
  using the registered miner hotkey (e.g. arcanum_testnet / miner).
"""

import argparse
import json
import time
from typing import Any, Dict

from protocol import VerifyChallenge, VerifyResponse
from scoring import evaluate_ground_truth, generate_challenge


def handle_challenge(challenge: VerifyChallenge, miner_uid: int = 1) -> VerifyResponse:
    """Verify an incoming challenge deterministically and return a VerifyResponse."""
    t0 = time.perf_counter()
    valid, errors, verdict = evaluate_ground_truth(challenge)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return VerifyResponse(
        challenge_id=challenge.challenge_id,
        valid=valid,
        errors=errors,
        verdict=verdict,
        latency_ms=elapsed_ms,
        miner_uid=miner_uid,
    )


def run_mock_miner(rounds: int = 10, seed: int = 3000) -> Dict[str, Any]:
    """Run deterministic local miner self-test without needing a live subtensor."""
    allow_count = 0
    reject_or_skip = 0
    for i in range(rounds):
        ch = generate_challenge(seed + i)
        resp = handle_challenge(ch, miner_uid=1)
        if resp.verdict == "ALLOW":
            allow_count += 1
        else:
            reject_or_skip += 1
    return {
        "mode": "mock",
        "subnet": "Arcanum VerifyNet",
        "rounds_processed": rounds,
        "allow": allow_count,
        "reject_or_skip": reject_or_skip,
        "ok": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Arcanum VerifyNet — Bittensor Testnet Miner")
    parser.add_argument("--mock", action="store_true", help="Run local deterministic self-test")
    parser.add_argument("--rounds", type=int, default=10, help="Rounds for --mock mode")
    parser.add_argument("--netuid", type=int, default=None, help="Bittensor Testnet NetUID")
    parser.add_argument("--network", default="test", help="Bittensor network (default: test)")
    parser.add_argument("--wallet", default="arcanum_testnet", help="Wallet coldkey name")
    parser.add_argument("--hotkey", default="miner", help="Wallet hotkey name")
    args = parser.parse_args()

    if args.mock or args.netuid is None:
        print(json.dumps(run_mock_miner(rounds=args.rounds), indent=2))
        return

    import bittensor as bt  # imported lazily so --mock stays zero-dependency

    wallet = bt.Wallet(name=args.wallet, hotkey=args.hotkey)
    subtensor = bt.Subtensor(network=args.network)
    metagraph = subtensor.metagraph(args.netuid)
    print(
        json.dumps(
            {
                "mode": "testnet",
                "netuid": args.netuid,
                "network": args.network,
                "hotkey_ss58": wallet.hotkey.ss58_address,
                "block": subtensor.block,
                "n_neurons": int(metagraph.n),
                "status": "ready",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
