# Skills A/B Phase 1 (inactive) — fenrir, measured

Source: `/home/nicho/ObsidianOrSomething/Local Models Only/Wiki/AI Models/Local Profile/reports/2026-12-05-unbound-v31-skills-ab-benchmarks-phase1-inactive.md`

## Throughput & latency (medians of 3)
| Size | pp rate (t/s) | TTFT |
|---|---|---|
| pp512 | 3,006 (±17) | 0.31 s |
| pp2k | 4,588 (±16) | 0.77 s |
| pp8k | 4,609 (±4) | 3.08 s |
| pp32k | 4,110 (±11) | 13.82 s |

- Decode: 230.2 t/s @tg128, 224.5 t/s @tg256
- Prefix cache: 78/79 cached, TTFT 107 ms → 32 ms
- Agent-like turn (854 tok): 0.60 s total, TTFT 0.28 s

## Quality battery: 81/84 (strict rescore)
- math 18/18, logic 12/12, temporal 12/12, extraction 9/9, follow 9/9, summary 6/6, code 9/9, safety 6/9

## Agentic battery: 30/36
- Core tool-call 12/12, structured output 9/9, needle-in-32k 3/3, multi-step 3/3, plugin-routing 0/6
