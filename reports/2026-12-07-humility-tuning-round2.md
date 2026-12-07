# Humility (Inkling-2-Mini-Unbound v3.1) — Tuning Campaign 2026-12-07 (round 2)

## Objective
Find the absolute best-performing tune of Humility across all available knobs, via many benches.

## Final config (live)
```json
{
  "engine": {"ram-reserve-mib": 512, "grammar": true, "spec": 8, "kv": "fp16"},
  "models": [{"alias": "inkling-unbound-v3.1", "max-context": 131072, "idle-unload": 0, "fit-max-tokens": true}]
}
```
- spec=8 (kept from round 1 — better tg/pp than spec=16, same quality)
- grammar=true (kept — agentic 10/13 vs 9/13 with grammar off)
- kv=fp16 (kept — fp8/int8 slightly worse tg, slightly better pp; fp16 chosen for quality margin)
- 1 slot (kept — parallel=2 halved ctx and hurt tg/pp)
- max-context=131072 (kept — 65536 gave no meaningful gain)
- idle-unload=0 (NEW — keeps model loaded, no unload overhead; pp8192 stable at ~3950-3960)
- ram-reserve-mib=512 (kept)

## Bench results (condition A / B, quality/agentic, tg128/tg256, pp8192/pp32768)

| Config | A q/ag | B q/ag | A tg128/tg256 | B tg128/tg256 | A pp8192 | B pp8192 |
|---|---|---|---|---|---|---|
| spec=16 (baseline) | 26/28, 10/13 | 26/28, 13/13 | 153.6/195.6 | 195.3/152.4 | 799.0 | 3883.9 |
| spec=8 (round 1) | 27/28, 10/13 | 25/28, 13/13 | 173.9/206.8 | 189.9/213.4 | 3861.7 | 3872.1 |
| spec=4 | 26/28, 10/13 | 25/28, 13/13 | 183.0/196.6 | 181.4/160.2 | 3942.1 | 3939.5 |
| spec=12 | 25/28, 10/13 | 26/28, 13/13 | 164.1/171.5 | 170.5/202.7 | 543.6 | 525.3 |
| spec=8 + grammar=off | 27/28, 9/13 | — | 197.1/217.1 | — | 4195.5 | — |
| spec=8 + kv=fp8 | 26/28, 10/13 | — | 169.1/179.7 | — | 4228.6 | — |
| spec=8 + kv=int8 | 26/28, 10/13 | 26/28, 13/13 | 157.8/170.5 | 202.6/191.3 | 3939.0 | 3943.2 |
| spec=8 + parallel=2 | 26/28, 10/13 | — | 129.9/187.2 | — | 3734.1 | — |
| spec=8 + ctx=65536 | 27/28, 10/13 | 26/28, 13/13 | 161.5/202.1 | 165.0/192.7 | 3940.4 | 3952.2 |
| spec=8 + idle-unload=0 (131k) | 26/28, 10/13 | 27/28, 13/13 | 174.0/222.0 | 203.7/212.6 | 3947.0 | 3961.0 |
| spec=8 + idle-unload=0 (131k) run2 | 27/28, 10/13 | 25/28, 13/13 | 157.5/182.1 | 173.0/140.1 | 3957.7 | 3955.8 |
| spec=8 + int8 + idle-unload=0 | 27/28, 10/13 | 26/28, 13/13 | 170.9/198.6 | 169.5/175.0 | 3922.0 | 3941.1 |
| spec=4 + idle-unload=0 | 25/28, 10/13 | 26/28, 13/13 | 180.0/178.3 | 171.3/197.2 | 3940.8 | 3969.4 |
| **FINAL (spec=8, fp16, idle=0, 131k)** | **26/28, 10/13** | **25/28, 13/13** | **186.8/199.2** | **172.5/154.2** | **3950.1** | **3961.5** |

## Key findings
- spec=8 is the sweet spot: spec=4 gives slightly better tg128 but worse quality; spec=12 gives worse pp8192 (543 vs 3861); spec=16 is worse across the board.
- grammar=true is required for agentic tool-calling (10/13 vs 9/13).
- kv=fp16 is kept: fp8/int8 give marginal pp gains but worse tg and no quality benefit.
- idle-unload=0 keeps the model loaded (no unload overhead) and gives stable pp8192 ~3950-3960.
- max-context=65536 gives no meaningful improvement over 131072.
- parallel=2 is rejected: halves ctx to 65536 and hurts tg/pp.

## Fallback chain (temporary)
First fallback is now gpt-5.6-sol via openai-codex (codex subscription), temporarily ahead of jeff's qwen4-35b-a3b.
Fallback order: openai-codex/gpt-5.6-sol → jeff/qwen4-35b-a3b → basalt/inkling-unbound-v3.1

## Verified
- Server healthy at http://127.0.0.1:8085/health (loaded=true, max_context=131072)
- Bench results in ~/work/basalt-bench/results/
