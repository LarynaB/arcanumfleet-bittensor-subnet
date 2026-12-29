"""Deterministic ground-truth challenge generator & anti-gaming incentive scorer.

Resists caching, Sybil farming, and weight-copying by generating fresh,
randomized, seeded ground-truth challenges every epoch (both valid and subtly
poisoned x402/risk payloads).
"""

import hashlib
import random
from typing import Any, Dict, List, Tuple

from protocol import VerifyChallenge, VerifyResponse

SUPPORTED_SCHEMES = {"exact"}
SUPPORTED_NETWORKS = {"solana-mainnet", "base-mainnet", "celo-mainnet", "bnb-testnet"}


def evaluate_ground_truth(challenge: VerifyChallenge) -> Tuple[bool, List[str], str]:
    """Deterministic reference verifier for ground-truth scoring."""
    errors: List[str] = []
    p = challenge.payload

    if challenge.payload_type == "x402_requirement":
        scheme = p.get("scheme")
        network = p.get("network")
        amount = p.get("maxAmountRequired")
        pay_to = p.get("payTo")

        if scheme not in SUPPORTED_SCHEMES:
            errors.append("unsupported_scheme")
        if network not in SUPPORTED_NETWORKS:
            errors.append("unsupported_network")
        if not isinstance(amount, str) or not amount.isdigit() or int(amount) <= 0:
            errors.append("invalid_amount")
        if not isinstance(pay_to, str) or len(pay_to) < 20:
            errors.append("invalid_pay_to")

        valid = len(errors) == 0
        return valid, errors, ("ALLOW" if valid else "REJECT")

    # risk_gate challenge
    gas_gwei = p.get("gas_gwei", 999.0)
    pool_depth_usd = p.get("pool_depth_usd", 0.0)
    impact_bps = p.get("est_impact_bps", 999.0)
    if not isinstance(gas_gwei, (int, float)) or gas_gwei > 5.0:
        errors.append("gas_cap_exceeded")
    if not isinstance(pool_depth_usd, (int, float)) or pool_depth_usd < 25_000.0:
        errors.append("pool_depth_too_low")
    if not isinstance(impact_bps, (int, float)) or impact_bps > 75.0:
        errors.append("route_impact_too_high")

    valid = len(errors) == 0
    return valid, errors, ("ALLOW" if valid else "SKIP")


def generate_challenge(seed: int) -> VerifyChallenge:
    """Create a fresh randomized challenge (valid or subtly poisoned)."""
    rng = random.Random(seed)
    nonce = hashlib.sha256(f"arcanum-verifynet-{seed}".encode("utf-8")).hexdigest()[:12]
    cid = f"ch-{seed}-{nonce[:6]}"

    if rng.random() < 0.5:
        payload: Dict[str, Any] = {
            "scheme": "exact",
            "network": rng.choice(sorted(SUPPORTED_NETWORKS)),
            "maxAmountRequired": str(rng.randint(1_000, 500_000)),
            "payTo": "0x" + hashlib.sha256(nonce.encode("utf-8")).hexdigest()[:40],
        }
        # 50% chance to inject a subtle poison fault
        if rng.random() < 0.5:
            fault = rng.choice(["scheme", "network", "amount", "payTo"])
            if fault == "scheme":
                payload["scheme"] = "free-pass"
            elif fault == "network":
                payload["network"] = "unknown-chain-999"
            elif fault == "amount":
                payload["maxAmountRequired"] = "-100"
            else:
                payload["payTo"] = "0x123"
        return VerifyChallenge(challenge_id=cid, payload_type="x402_requirement", payload=payload, nonce=nonce)

    payload = {
        "gas_gwei": round(rng.uniform(0.5, 9.0), 2),
        "pool_depth_usd": round(rng.uniform(5_000.0, 120_000.0), 2),
        "est_impact_bps": round(rng.uniform(10.0, 140.0), 1),
    }
    return VerifyChallenge(challenge_id=cid, payload_type="risk_gate", payload=payload, nonce=nonce)


def score_response(challenge: VerifyChallenge, response: VerifyResponse) -> float:
    """Score a miner response in [0.0, 1.0].

    - Exact validity + verdict match: 0.70 (0.0 total if wrong on poisoned payload!)
    - Exact error-code set match: 0.20
    - Latency bonus (< 200ms): up to 0.10
    """
    if response.challenge_id != challenge.challenge_id:
        return 0.0

    gt_valid, gt_errors, gt_verdict = evaluate_ground_truth(challenge)

    # Hard anti-gaming penalty: approving a poisoned payload scores 0.0
    if response.valid != gt_valid or response.verdict != gt_verdict:
        return 0.0

    score = 0.70
    if set(response.errors) == set(gt_errors):
        score += 0.20
    elif gt_errors and set(response.errors).intersection(set(gt_errors)):
        score += 0.10

    lat = max(0.0, float(response.latency_ms))
    if lat <= 50.0:
        score += 0.10
    elif lat < 500.0:
        score += round(0.10 * (1.0 - (lat - 50.0) / 450.0), 4)
    return round(min(1.0, score), 4)


def normalize_weights(scores: Dict[int, float]) -> Dict[int, float]:
    """Normalize miner scores into Bittensor subtensor weight vector summing to 1.0."""
    positives = {uid: max(0.0, float(val)) for uid, val in scores.items()}
    total = sum(positives.values())
    if total <= 0.0:
        return {uid: 0.0 for uid in positives}
    return {uid: round(val / total, 6) for uid, val in positives.items()}
