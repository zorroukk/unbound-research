# Inkling Unbound v3.1 — Research & Tuning Log

Private repo consolidating all research, benchmarks, and tuning notes for the local Inkling-2-Mini-Unbound-v3.1 model on fenrir (RTX 3090 24GB, 14GB RAM).

**Model:** `inkling-unbound-v3.1` — **"Humility"** (official name, Nacho 2026-12-07): Inkling-2-Mini-Unbound v3.1 (nokeepai/Inkling-2-Mini-Unbound v3.1)
**Pack:** `/home/nicho/models/Inkling-2-Mini-Unbound-v3.1-NVFP4-q8.basalt` (19 GB, NVFP4-q8, sha256 `4daef29325bae3dc8cb07d435204087855be0cfda78dc9ac7c7e317a10c7301c`)
**Engine:** Basalt (custom sm_86 build f897e08391)
**Serving:** systemd user unit `basalt-unbound.service` on `127.0.0.1:8085/v1`
**Hermes profile:** `local` — provider `basalt` (alias `unbound`)

## Quick reference

| Metric | Value |
|---|---|
| Prefill (cold, 9628 tok) | ~4,570 t/s |
| Prefill (pp16384) | 4,686 t/s |
| Prefill (pp65536) | 3,971 t/s |
| Prefill (pp512/2k/8k/32k) | 3,006 / 4,588 / 4,609 / 4,110 t/s |
| Decode (struct) | 334 t/s |
| Decode (tg128) | 230 t/s |
| Decode (tg256) | 224 t/s |
| Decode (final tuned) | 162–172 t/s |
| Decode (through Hermes) | ~139 t/s |
| Max context | 131072 (config) / 65536 (proven stable) |
| Draft acceptance (struct) | 88.3% |
| Draft acceptance (conv) | 57.3% |
| Draft acceptance (prose) | 41.2% |

## Structure

- `benchmarks/` — historical bench results (basalt-bench, skills A/B, tuning iterations)
- `tuning-notes/` — engine knob decisions and rationale
- `reports/` — dated session reports
- `assets/` — supporting files

## Current state (2026-12-07)

- Service running: `basalt-unbound.service` (Restart=always, RestartSec=1, watchdog every 30s)
- Config: `basalt-unbound.json` — **spec=8**, grammar on, fp16, 1 slot, ram-reserve-mib=512, max-context=131072, idle-unload=1800, port 8085
- Hermes: provider `basalt` + alias `unbound`, fallback chain = jeff qwen4-35b-a3b → ollama-local/inkling2-mini-64k
- NVML broken (driver drift 595.112 vs kernel 595.99) — reboot outstanding; CUDA still loads
- 2026-12-07 tuning pass: spec=8 beats spec=16 (tg 178 vs 154 t/s, pp 8k/32k ~3.9k vs ~0.8k/2.3k); grammar off and kv=fp8 and parallel=2 all rejected (see reports/2026-12-07-humility-tuning-pass.md)
- Head-to-head vs qwen4-35b-a3b (jeff): Humility 25/28 vs qwen 23/28 on the quality battery
