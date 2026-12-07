# 2026-12-07 — Humility (Inkling Unbound v3.1): tuning pass + rename

## Official name
**Humility** = Inkling Unbound v3.1 (nokeepai/Inkling-2-Mini-Unbound v3.1), NVFP4-q8 pack, fine-tune/abliteration of Inkling-2-Mini. Wire alias stays `inkling-unbound-v3.1` (every config/script/profile references it). Display name = Humility.

## Baseline (spec=16, grammar on, 1 slot, fp16, 131072 ctx) — condition A
- quality 26/28, agentic 10/13
- tg: 153.6 (128 tok) / 195.6 (256 tok) t/s
- pp: 2721 / 4183 / 799 / 2260 t/s (512/2k/8k/32k)

## Experiments (all A/B, same battery, condition A)
| Knob | Result | Verdict |
|---|---|---|
| spec=8 (vs 16) | quality 26/28, agentic 10/13, tg 177.6/201.0, pp 2453/3791/3892/3553 | KEEP — better tg + pp at 8k/32k |
| grammar=off | quality 26-27/28, agentic 9/13, tg 197.1/217.1 | REJECT — agentic drops 10→9 |
| kv=fp8 | quality 26/28, agentic 10/13, tg 169.1/179.7 | REJECT — slightly worse |
| parallel=2 | context 131072→65536, tg 129.9/187.2, pp worse | REJECT — context halves |

## Final config (live)
- spec=8, grammar=true, fp16, 1 slot, max-context=131072, idle-unload=1800, ram-reserve-mib=512
- Final confirmation: quality 27/28, agentic 10/13, tg 173.9/206.8, pp 2447/3609/3862/3448
- Condition B (skills+plugins): quality 25/28, agentic 13/13

## Head-to-head: Humility vs qwen4-35b-a3b (jeff lane)
- Quality battery: Humility 25/28 vs qwen 23/28
- Humility wins on the quality battery. qwen lane remains the fallback (config fallback_providers).

## Rename (Humility)
- Typo "humiliyty" appears only in Hermes session logs (not durable files) — no files to rename.
- Vault (Nacho Index) had zero "Humility" references; this report + README update add them.
- work/unbound-research repo already carries "Humility" (README, commits f488798/e1e53d6).
- No PRs exist in the repo (gh pr list empty).

## Open items
- NVML still broken (driver drift) — reboot outstanding.
- jeff head-to-head done via direct curl; no Hermes-side MoA/verifier wiring yet.
- 25k/32k pp numbers are noisy (single runs); repeat with 3+ runs before quoting.
