"""Arcanum VerifyNet — Bittensor Subnet Protocol (Track 1: Build a Subnet).

Defines the VerifySynapse payload exchanged between Validators and Miners.
Works standalone (zero-dep) for fast local testing and wraps bittensor.Synapse
automatically when bittensor is installed.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class VerifyChallenge:
    challenge_id: str
    payload_type: str  # "x402_requirement" | "risk_gate"
    payload: Dict[str, Any]
    nonce: str


@dataclass
class VerifyResponse:
    challenge_id: str
    valid: bool
    errors: List[str] = field(default_factory=list)
    verdict: str = "SKIP"  # "ALLOW" | "SKIP" | "REJECT"
    latency_ms: float = 0.0
    miner_uid: Optional[int] = None
