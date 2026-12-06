# Tuning iterations — 2026-12-06

Source: `/home/nicho/ObsidianOrSomething/Local Models Only/Wiki/AI Models/Local Profile/reports/2026-12-06-unbound-v31-tuning.md`

## Baseline (as shipped)
- pp ~4,534 t/s (cold, 9628 tok)
- tg ~156–161 t/s

## Iterations
| Config | pp | tg | Verdict |
|---|---|---|---|
| spec=16 | ~4,604 t/s | ~156–162 t/s | +1.5% pp, flat tg |
| spec=16 + kv=int8 | ~4,573–4,578 t/s | ~149–154 t/s | flat/slightly worse |
| spec=16 + prefill=32768 | ~4,573–4,575 t/s | ~159–161 t/s | flat |
| spec=16 + suffix-draft=0 | ~4,568–4,569 t/s | ~157–168 t/s | flat |
| spec=16 + adapt-every=4 | ~4,566–4,568 t/s | ~150–159 t/s | flat |
| spec=16 alone (final) | ~4,550–4,568 t/s | ~162–172 t/s | kept |

## Final config
```json
{ "ram-reserve-mib": 512, "spec": 16 }
```

## Verdict
Marginal gains only: pp +0.4–1.5%, tg +0–5%. No knob moved the needle beyond noise. Engine is near its floor for this model/hardware. spec=16 kept (small pp win, no downside). kv=int8, prefill=32768, suffix-draft=0, adapt-every=4 all dropped.
