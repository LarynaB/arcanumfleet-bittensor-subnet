# Arcanum VerifyNet — 2026 Bittensor Global Hackathon (Track 1: Build a Subnet)

- **Live Web Simulator:** https://arcanumfleet.tech/verifynet.html

**Arcanum VerifyNet** is a deterministic **x402 & DeFi risk verification subnet** on Bittensor. Validators generate fresh, randomized ground-truth challenges (including 50% subtly poisoned payloads) every epoch so honest verifier miners earn emissions while lazy or weight-copying miners are penalized to `0.0` on poisoned inputs.

## Quickstart & Tests

```bash
python3 -m unittest discover tests -v
python3 validator.py --rounds 25
```
