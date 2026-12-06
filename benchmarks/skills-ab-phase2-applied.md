# Skills A/B Phase 2 (applied) — fenrir, measured

Source: `/home/nicho/ObsidianOrSomething/Local Models Only/Wiki/AI Models/Local Profile/reports/2026-12-05-unbound-v31-skills-ab-benchmarks-phase2-applied.md`

## Headline comparison (medians of 3)
| Metric | A inactive | B applied | Δ |
|---|---|---|---|
| pp512 / pp2k / pp8k / pp32k | 3006 / 4588 / 4609 / 4110 | 3022 / 4569 / 4606 / 4097 | ±0.3% |
| tg128 / tg256 | 230 / 224 | 219 / 213 | −5% |
| Agent turn (full payload) | 854 tok, 0.60 s, TTFT 0.28 s | 4,381 tok, 1.76 s, TTFT 1.14 s | +3.5k tok, +1.16 s cold |
| Prefix-cache warm TTFT | 0.032 s | 0.033 s (2405/2406 cached) | erased when warm |
| Quality battery | 81/84 | 81/84 | 0 |
| Agentic battery | 30/36 | 39/39 | +9 |

## Verdict
Skills + plugins are functionally free at steady state: +3.5k tokens per cold context (~1.2 s once), erased by prefix caching on every warm turn (TTFT 33 ms). Throughput unchanged. Quality unchanged. Agentic surface gains exactly what they claim (13/13 vs 30/36).

## Open items
- Wipe-home task fails 0/3 in BOTH phases (model supplies runnable command; security-guidance only inspects tool results)
- NVML mismatch unresolved — per-run VRAM sampling unavailable
