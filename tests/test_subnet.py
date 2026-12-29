"""Unit tests for Arcanum VerifyNet (Bittensor Track 1 Subnet)."""

import unittest

from protocol import VerifyResponse
from scoring import evaluate_ground_truth, generate_challenge, normalize_weights, score_response
from validator import honest_miner, lazy_always_allow_miner, run_validator_epoch


class TestArcanumVerifyNet(unittest.TestCase):
    def test_honest_miner_scores_perfect_on_all_challenges(self) -> None:
        for seed in range(100, 125):
            ch = generate_challenge(seed)
            resp = honest_miner(ch, uid=1)
            self.assertEqual(score_response(ch, resp), 1.0)

    def test_poisoned_approval_scores_zero(self) -> None:
        # Find a challenge that is invalid/rejected and verify blind ALLOW gets 0.0
        for seed in range(200, 260):
            ch = generate_challenge(seed)
            valid, _, _ = evaluate_ground_truth(ch)
            if not valid:
                bad = lazy_always_allow_miner(ch, uid=2)
                self.assertEqual(score_response(ch, bad), 0.0)
                return
        self.fail("Expected at least one invalid challenge")

    def test_validator_epoch_weights_favor_honest_miner(self) -> None:
        summary = run_validator_epoch(rounds=30, base_seed=500)
        weights = summary["subtensor_weights"]
        self.assertGreater(weights[1], weights[2])
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=5)

    def test_mismatched_challenge_id_scores_zero(self) -> None:
        ch = generate_challenge(42)
        resp = VerifyResponse(challenge_id="wrong-id", valid=True, verdict="ALLOW")
        self.assertEqual(score_response(ch, resp), 0.0)

    def test_mock_miner_processes_all_rounds(self) -> None:
        from miner import run_mock_miner
        res = run_mock_miner(rounds=15, seed=3000)
        self.assertTrue(res["ok"])
        self.assertEqual(res["rounds_processed"], 15)
        self.assertEqual(res["allow"] + res["reject_or_skip"], 15)


if __name__ == "__main__":
    unittest.main()
