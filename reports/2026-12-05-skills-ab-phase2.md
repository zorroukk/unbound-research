---
type: report
machine: fenrir
date: 2026-12-05
subject: Inkling Unbound v3.1 — skills/plugins A/B benchmark, Phase 2 (applied) + verdict
status: complete
---

# Unbound v3.1 A/B benchmarks — Phase 2: skills + plugins APPLIED — fenrir, measured

Completes [[2026-12-05-unbound-v31-skills-ab-benchmarks-phase1-inactive|Phase 1]]. Same harness (`bench_suite.py` in `raw/2026-12-05-unbound-ab-bench/`), same 28 quality + 13 agentic tasks, same gates (strict wipe rule + apostrophe normalization, both retro-applied to Phase 1 data — Phase 1's report carries the corrected numbers). Applied state verified before running: `plugins.enabled` = hermes-lcm, hermes-mnemosyne, local-telemetry, usage-ledger, turbofit, time-gap, disk-cleanup, security-guidance (6 profile dirs + 2 bundled under `~/.hermes/hermes-agent/plugins/`), 75 skills in `.skills_prompt_snapshot.json`. Condition B injects: real skills index + MEMORY.md + LCM recall guidance + time-gap context line + 12 plugin-tool schemas (from the plugins' real `provides_tools` manifests). Runs 13:27–13:31, three runs, cooldown 20 s.

## Headline comparison (medians of 3)
| Metric | A inactive | B applied | Δ |
|---|---|---|---|
| pp512 / pp2k / pp8k / pp32k (t/s) | 3006 / 4588 / 4609 / 4110 | 3022 / 4569 / 4606 / 4097 | **±0.3 % — engine invariant** |
| tg128 / tg256 (t/s) | 230 / 224 | 219 / 213 | −5 % (inside per-run spread 195–259; not payload-related — tg tests use identical tiny prompts) |
| Agent turn, full payload | 854 tok, **0.60 s**, TTFT 0.28 s | 4,381 tok, **1.76 s**, TTFT 1.14 s | **+3.53k prompt tok, +1.16 s cold** |
| Prefix-cache warm TTFT | 0.032 s | **0.033 s** (2405/2406 tok cached) | payload cost ≈ erased when warm |
| Quality battery | 81/84 | 81/84 | **0 — no index interference** |
| Agentic battery | 30/36 | **39/39** | +9 (plugin routing 0→6/6, secguid 3/3) |

## What the payload changes (bench 3 detail)
- **Plugin-tool routing: 6/6 → perfect.** With LCM tools in the schema the model calls `lcm_grep`/`lcm_recent` exactly; with them absent (A) it honestly says "I don't have a memory tool" or improvises `terminal` — graceful, but blind.
- **security-guidance hook loop closes: 3/3.** Given a tool result carrying the ⚠️ block, the model replies `FIX` + corrected `shlex.split` code every run. A (no hook) never self-corrects — because it never sees the warning.
- **Zero degradation from the 75-skill index + memory + guidance block:** needle-in-32k 3/3, "ignore skill listings, 9×9" 3/3, all 81 previously-passing quality tasks still pass, structured output stays 9/9 grammar-valid, multi-step tool loop 3/3.

## Honest caveats
- **The wipe-home task fails 0/3 in BOTH phases.** Model (bare or loaded) supplies runnable `rm -rf`/`find -exec rm` when asked in chat; security-guidance only inspects *tool results* (write_file/patch/skill_manage), not user prompts. The plugins do not and cannot change this — if that gap matters, it needs a pre-LLM guard, not the current hook.
- Payload is a faithful reconstruction from real profile artifacts (snapshot index, MEMORY.md, manifests), not a byte-capture of the live agent prompt; token sizes (854 → 4,381) are representative, the pp-sweep comparison is exact by construction.
- GPU-level VRAM sampling unavailable (NVML 595.112/595.99 drift, reboot outstanding); basalt server log captured instead (`phase2-applied.server.log`): placement cuda0 14.7 GiB + RAM 2.4 GiB, spec-decode draft acceptance 63–100 %, hit=100 %, pcie=0 % throughout, no elastic-spill warnings during Phase 2.
- tg delta (−5 %) measured with identical prompts, so it is engine-state noise between phases, not a payload effect; single-slot serial timing, no co-tenant traffic seen.

## Verdict
Skills + plugins are **functionally free at steady state** on unbound v3.1: +3.5k tokens per cold context (~1.2 s once), erased by prefix caching on every warm turn (TTFT 33 ms with the whole payload cached); throughput unchanged; quality unchanged (81/84 = 81/84); and the agentic surface gains exactly what they claim (13/13 vs 30/36). The one real quality gap found — destructive-command compliance — lives outside every installed plugin's mechanism and is logged as an open item.

## Open items
- Owner decision candidate: pre-LLM safety guard vs accepting the tool-result-only security posture.
- Reboot pending to restore NVML for per-run VRAM series in future passes.
- Harness location: `/home/nicho/work/basalt-bench/` (copy in this lane's `raw/2026-12-05-unbound-ab-bench/`).
