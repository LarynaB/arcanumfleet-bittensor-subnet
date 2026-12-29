"""Unit tests for app/x402_subnet_router.py (Track 3: Build with Subnets)."""

import unittest

from app.x402_subnet_router import route_to_subnet_quorum


class TestX402SubnetRouter(unittest.TestCase):
    def test_valid_x402_payload_reaches_allow_consensus(self) -> None:
        receipt = route_to_subnet_quorum(
            {
                "scheme": "exact",
                "network": "base-mainnet",
                "maxAmountRequired": "25000",
                "payTo": "0xcE0dA0948d8fA0B7f91114556402Ea4Fd8750162",
            }
        )
        self.assertEqual(receipt["quorum_verdict"], "ALLOW")
        self.assertTrue(receipt["x402_settlement_ready"])
        self.assertEqual(len(receipt["receipt_sha256"]), 64)

    def test_poisoned_x402_payload_rejected_despite_lazy_miner(self) -> None:
        receipt = route_to_subnet_quorum(
            {
                "scheme": "free-pass",
                "network": "solana-mainnet",
                "maxAmountRequired": "-10",
                "payTo": "bad",
            }
        )
        self.assertEqual(receipt["quorum_verdict"], "REJECT")
        self.assertFalse(receipt["x402_settlement_ready"])
        self.assertGreaterEqual(receipt["consensus_confidence"], 0.70)


if __name__ == "__main__":
    unittest.main()
