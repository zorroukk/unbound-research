# Basalt lane knobs for fenrir (Inkling Unbound v3.1)

Source: `/home/nicho/ObsidianOrSomething/Local Models Only/Wiki/AI Models/Local Profile/tuning-notes/2026-12-05-basalt-unbound-lane-knobs.md`

- **Port 8085, not 8080**: 8080 holds an unidentified loopback service. Not Basalt. Don't assume it's yours to evict.
- **max-context 65536**: matches the day's bench matrix (pp65536 @ 3,971 t/s passed). 131072 is not serviceable (spill plan 4,627 MiB short on 24 GB VRAM / 14 GB RAM).
- **idle-unload 1800 (not idle-sleep)**: idle-sleep keeps weights in RAM — fenrir has 14 GiB total and the pack is 19 GB, so sleep would thrash. Full unload is the only honest idle mode.
- **kv default fp16**: Inkling 2 Mini accepts fp16/fp8/int8; the successful 64K bench shape fits fp16 (17.1 GiB resident), so no lossy KV needed. Revisit `kv: int8` only if Ollama co-residency is ever attempted.
- **No `--lazy`**: startup load measured 6.2 s from SSD — lazy would only add a stall to the first message for no gain.
- **Ollama co-residency is the tuning trap**: 17.1 GiB (basalt) + 16 GB (inkling2-mini-64k) > 24 GiB card. Lane switch = `systemctl --user stop basalt-unbound` first, or wait out the 30-min idle unload.
- **Thinking model**: reasoning streams in `reasoning_content`, empty `content` under a small budget is the classic symptom, not a dead server. Profile keeps `model.max_tokens: 16384` — do not lower for "responsiveness".
