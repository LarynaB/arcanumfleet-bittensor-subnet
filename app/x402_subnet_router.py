"""Arcanum VerifyNet × x402 Consumer Agent Router (Track 3: Build with Subnets).

Routes x402 payment-requirement and DeFi risk verification requests across a
weight-ranked quorum of Arcanum VerifyNet miners, producing a deterministic
Consensus Verification Receipt resistant to adversarial minority miners.

Usage:
  python3 app/x402_subnet_router.py --demo
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from protocol import VerifyChallenge, VerifyResponse
from validator import honest_miner, lazy_always_allow_miner


def route_to_subnet_quorum(
    payload: Dict[str, Any],
    payload_type: str = "x402_requirement",
    miner_weights: Dict[int, float] = None,
) -> Dict[str, Any]:
    """Query weighted subnet miners and compute a consensus verification receipt."""
    weights = miner_weights or {1: 0.72, 2: 0.28}
    nonce = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    ch = VerifyChallenge(
        challenge_id=f"x402-{nonce}",
        payload_type=payload_type,
        payload=payload,
        nonce=nonce,
    )

    responses: List[VerifyResponse] = [
        honest_miner(ch, uid=1),
        lazy_always_allow_miner(ch, uid=2),
    ]

    verdict_weights: Dict[str, float] = {}
    for resp in responses:
        w = float(weights.get(resp.miner_uid or 0, 0.0))
        verdict_weights[resp.verdict] = round(verdict_weights.get(resp.verdict, 0.0) + w, 6)

    winner = max(verdict_weights.items(), key=lambda kv: kv[1])
    quorum_verdict, confidence = winner[0], winner[1]

    receipt_body = {
        "subnet": "Arcanum VerifyNet",
        "challenge_id": ch.challenge_id,
        "payload_type": payload_type,
        "quorum_verdict": quorum_verdict,
        "consensus_confidence": round(confidence, 4),
        "x402_settlement_ready": quorum_verdict == "ALLOW" and confidence >= 0.60,
        "miner_votes": [
            {
                "uid": r.miner_uid,
                "weight": weights.get(r.miner_uid or 0, 0.0),
                "verdict": r.verdict,
                "errors": r.errors,
            }
            for r in responses
        ],
    }
    receipt_hash = hashlib.sha256(json.dumps(receipt_body, sort_keys=True).encode("utf-8")).hexdigest()
    receipt_body["receipt_sha256"] = receipt_hash
    return receipt_body


def main() -> None:
    parser = argparse.ArgumentParser(description="Arcanum VerifyNet x402 Subnet Router")
    parser.add_argument("--demo", action="store_true", help="Run valid + poisoned x402 quorum demo")
    args = parser.parse_args()

    valid_payload = {
        "scheme": "exact",
        "network": "solana-mainnet",
        "maxAmountRequired": "10000",
        "payTo": "5jMAkAz9ZmqwCURA2AsJ5kjnY5t5Aofv5oZTRGCs2b16",
    }
    poisoned_payload = {
        "scheme": "free-pass",
        "network": "unknown-chain-999",
        "maxAmountRequired": "-50",
        "payTo": "0x123",
    }
    print(json.dumps({
        "valid_x402_receipt": route_to_subnet_quorum(valid_payload),
        "poisoned_x402_receipt": route_to_subnet_quorum(poisoned_payload),
    }, indent=2))


if __name__ == "__main__":
    main()
