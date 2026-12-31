# Arcanum VerifyNet — 2026 Bittensor Global Hackathon (Unified 3-Layer Stack)

- **Live Bittensor Testnet NetUID:** **`827`** (`--network test`, validator & miner hotkeys registered)
- **Demo Video:** https://youtu.be/5KkhZlo4Gl4
- **Live Web Simulator:** https://arcanumfleet.tech/verifynet.html
- **Public Repository:** https://github.com/LarynaB/arcanumfleet-bittensor-subnet

**Arcanum VerifyNet** unifies all three Bittensor ecosystem layers into one open-source, deterministic **x402 & DeFi risk verification** stack:

1. **Track 1 — Build a Subnet (`protocol.py`, `scoring.py`, `validator.py`):**
   - Deterministic x402 payment-requirement & DeFi risk-gate verification subnet.
   - Validators generate fresh randomized ground-truth challenges (50% subtly poisoned) every epoch so honest verifier miners earn emissions while lazy or weight-copying miners score `0.0` on poisoned payloads.
2. **Track 2 — Tools & Infrastructure (`tools/subnet_guard.py`):**
   - **Arcanum SubnetGuard** CLI: adversarial stress-testing (`Honest` vs `Lazy Always-ALLOW` vs `Weight-Copier` vs `Random Guesser`) and `p50/p95/p99` verifier latency benchmarking (`89,211 ops/sec`).
3. **Track 3 — Build with Subnets (`app/x402_subnet_router.py`):**
   - **x402 Consumer Agent Router**: routes x402 payment verification through a weight-ranked subnet quorum and outputs a SHA-256 **Consensus Verification Receipt** (`x402_settlement_ready: true/false`).

## Quickstart & Tests

```bash
python3 -m unittest discover tests -v
python3 validator.py --rounds 25
python3 tools/subnet_guard.py stress-test --rounds 50
python3 tools/subnet_guard.py benchmark --rounds 200
python3 app/x402_subnet_router.py --demo
```
