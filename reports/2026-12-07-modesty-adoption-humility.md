# Modesty → Humility: what we take from Jeff's repo for fenrir's 3090

Date: 2026-12-07 · Source repo: `~/work/modesty` (fork of lEWFkRAD/modesty, branch state `fix/csrf-origin-guard-and-ui-bugs`, origin/main at bcd3e4b "Modesty V6 Modular Rack")

## 0. Official naming

**Inkling Unbound v3.1 is officially named "Humility"** (Nacho, 2026-12-07).
The wire alias stays `inkling-unbound-v3.1` — every config, script, and Hermes profile references it, and renaming the API id would break blackwell/local/natiinatt configs, basalt-bench scripts, and hel-setup.ps1 for zero gain. "Humility" is the display/official name; recorded in Mnemosyne canonical identity and this repo's README. Optional later: test a second basalt model entry with `alias: humility` so `-m humility` works (needs a service restart + VRAM double-count check; do it when the box is idle).

## 1. What the repo actually is

A single-binary Rust agent harness (8 crates, 196 offline tests, ~9.7 MiB release binary — our build here is 10,060,048 bytes, matches) designed as a **thin outer membrane around the inference engine**. The engine does cognition; Modesty owns the seven things an engine should never do: encrypted secrets, tiered after-effects + tamper-evident audit, KV-cache-preserving agent loop + subagents + durable jobs, closed-loop RSI telemetry, MCP plugins + gateways, the cockpit surfaces (Electron/TUI/PWA/iOS), and portable-leash mode. `modesty serve` binds in ~11 ms cold, idles at 7.45 MiB RSS.

## 2. What is ALREADY live on fenrir (verified 2026-12-07)

- `modesty.service` (systemd user, active): `target/release/modesty serve --bind 0.0.0.0:8790`, config `~/.modesty/config.toml` → **basalt :8085, model `inkling-unbound-v3.1` (Humility), `tir_mode = "off"`**, hindsight retain on, fleet plugin eager. `/api/health` returns basalt ctx=131072 loaded=true.
- `modesty-voice` STT + TTS services running (pid 3197/3198) — the bed-mode voice lane already exists.
- Live data stores: `rsi.db` (23 turns captured), `sessions.db` (41 messages), `audit.db` (hash-chained), `jobs.db`, `vault.enc`.
- `modesty rsi status` works today: scorecard shows cache hit 29.3%, median decode 27.2 t/s end-to-end through the harness (vs 162–172 t/s raw basalt decode — the gap is tool-round overhead, which is exactly what the scorecard exists to surface).

So this is not a "port it someday" exercise — the harness is already wired to Humility on the 3090. The work below is about **using its machinery deliberately**.

## 3. The one thing that does NOT transfer: native TIR

Jeff's inner-loop trick (`X-Basalt-TIR: kernel_merge`, read/search/calc/shadow-test inside a single GPU streaming turn) is a Barbatos/Blackwell feature. Verified: **no TIR symbols anywhere in fenrir's basalt sm_86 build** (`grep -r "kernel_merge\|X-Basalt-TIR" src/ include/` → empty; docs/running.md silent). Our Ampere card runs modesty in standard OpenAI tool-calling mode — which `~/.modesty/config.toml` already sets correctly (`tir_mode = "off"`). Do not chase TIR on the 3090; chase everything else.

## 4. Adoption map — how each piece improves our 3090

### 4.1 KV-fold + frozen per-turn prompt (modesty-core) — highest value
`compose_system_prompt()` hot-loads SOUL/USER/MEMORY once per user turn and freezes it across all tool rounds; `fold_completed_turns_history()` keeps the active turn verbatim while stripping prior turns' reasoning and folding stale >2 KB tool outputs. On a 24 GB card running Humility at 131k context, this is the difference between re-prefilling a huge prefix every agent round vs. staying on basalt's warm prefix cache (basalt already logs `hit=100.0%` on warm runs — folding protects that under tool-heavy load).
**Action:** run long agentic/tuning sessions through `modesty serve` (:8790) against :8085, or port the fold rules into the Hermes `local` profile's lcm hygiene settings. Cheap, immediate.

### 4.2 RSI telemetry loop (modesty-rsi) — the continuous measurement layer
Zero-PII per-turn traces with automatic anomaly tags (`low_decode_tps`, `kv_rollback_spike`, `tir_bypass_burst`, `tir_error_retry`), TIR-efficiency + KV-hit scorecards, and prioritized JSONL export (bad feedback & anomalies first) for offline training.
**Action:** make this Humility's ongoing instrument panel on fenrir. `modesty rsi export ./traces.jsonl` becomes raw material for the inkling2-3090-tuning lane (measurements.csv / bench-log.jsonl) and future LoRA/abliteration/quant-ladder passes. Closes measure→tune→re-measure without writing new harness code. Note: the scorecard's "pre-TIR" baselines are Jeff's Blackwell numbers; on fenrir the reference points are our own (raw decode 162–172 t/s, draft acceptance 88.3%/57.3%/41.2% struct/conv/prose).

### 4.3 Bench harnesses (bench/) — retarget and we get 3090 numbers we don't have
- `gui_backend_profiler.py`: drives the exact HTTP/SSE endpoints the GUI uses over an 8-turn session while polling `/api/status` + `/api/sessions`; measures TTFE, TTFT, max silent inter-event gap (UI-freeze detector), SSE event rate, per-turn wall/decode/TIR-hops/rollbacks/folds, concurrent-poll p50/p95 latency, approval-continuation latency, service RSS. **Runs as-is against our live :8790 modesty service** (needs `~/modesty-bench/long_horizon_proj` fixture via its own setup).
- `phase2_kv_endurance.py`: self-contained fixture generator + suites A/B/C with ground truth (6-turn growing-context KV endurance on a 20-file repo; multi-file refactor verified by unittest + test-file SHA; 25k-line log forensics + JSON join). Currently hardcoded `BASALT_BASE = http://127.0.0.1:8010`, model `inkling2-mini`, and a `kernel_token_file` that doesn't exist here. **Port = three edits**: base_url → `http://127.0.0.1:8085/v1`, model → `inkling-unbound-v3.1`, drop the token file + set `tir_mode = "off"` in the generated config. Then we finally have KV-endurance and agentic pass/fail data for Humility at 131k on the 3090.
- `run_swebench_modesty.py`: deterministic SWE-bench Lite evaluator (clean checkout at base_commit, run `modesty --yolo`, apply official test_patch, execute FAIL_TO_PASS/PASS_TO_PASS). Needs the `~/modesty-bench` fixtures (all-tasks json + sympy checkout) and the same endpoint retarget. Jeff's headline: 60.0% on the SymPy subset at 61 TIR hops — on fenrir the same 5 tasks become our Ampere comparison point.

**Action:** do the phase2 retarget when the box is idle (today: 12 GiB RAM used, 8.8 GiB swap in use — respect the RAM-gate discipline we already installed for basalt-unbound). Results feed 4.2's lane.

### 4.4 Secrets vault + redactor (modesty-secrets)
XChaCha20-Poly1305 vault (`vault.enc`, already initialized here), Argon2id/keyfile unlock, volatile zeroization on drop/overwrite, scoped `secret://scope/name` handles, and a single-pass zero-regex `SecretRedactor` scrubbing vault literals + `sk-…`/`ghp_…`/`xox…`/`Bearer …`/PEM from tool outputs, audit entries, and RSI traces.
**Action:** our lanes keep `QWEN_GUEST_TOKEN` etc. in plaintext env. Adopting the vault + redactor means RSI exports and audit rows are provably credential-free — the prerequisite for making telemetry shareable with Jeff or trainable offline.

### 4.5 Tamper-evident audit chain (modesty-effects)
SQLite trigger-locked append-only `audit.db` (BEFORE UPDATE/DELETE triggers abort tampering) with per-row SHA-256 hash chaining, verifiable via `verify_chain()` / `POST /api/audit/verify`. Plus tiered effect policies (Auto/Confirm/Deny), hard-deny destructive patterns that survive `--yolo`, SSRF private-IP blocking, and atomic diff application with symlink-escape checks + rollback backups.
**Action:** already initialized on fenrir — keep it. It's the auditable record of every agent mutation on the sovereign lane, and the deny-pattern precedence is a good model for Hermes' `command_allowlist` discipline.

### 4.6 Durable jobs + timer re-entry
Crash-resumable long-running jobs (`jobs.db`) with fenced leases and phase narratives, plus `deploy/systemd/modesty-jobs-reentry.{service,timer}` — a 5-min flock'd heartbeat tick that resumes any job whose lease isn't live, with missed-fire detectability (`scheduler-health`, gap > 2× interval) and Persistent=true boot catch-up.
**Action:** this is the right shape for overnight fenrir runs (quant ladder, ctx sweeps, soak tests): lease-fenced, resumable, observable. Matches the systemd+RAM-gate discipline basalt-unbound already uses.

### 4.7 self_rebuild discipline (scripts/self_rebuild.sh)
Test-gated self-evolution: `node --check` UI syntax → back up last-known-good binary → `cargo test --offline` (aborts before building if any test fails) → atomic install → git checkpoint → health-checked restart with automatic rollback.
**Action:** adopt as the standing convention for changes to live fenrir lanes (basalt-bench scripts, tuning configs, Hermes profile evolutions): never ship an untested change to something running; always keep a `.last-good`.

### 4.8 Subagent fleet persistence
`spawn/wait/list/inspect/steer/pause/resume/stop/kill` with SQLite `subagent_runs` persistence, live SSE fan-out, mid-flight steering, session-scoped isolation. Hermes' `delegate_task` covers most of this; modesty's addition is crash-persistent steering state — relevant when children run against Humility on a loaded box and a session dies mid-flight.

### 4.9 Cockpit surfaces (optional)
Zero-build Electron desktop (13 themes), native Ratatui TUI (fleet cockpit, model/session pickers, GPU/TIR sidebar), embedded iPhone PWA served straight from :8790 with cookie auth + voice STT/TTS, and the Promarchus Build Watch authenticated reverse proxy. The TUI is the lightest way to drive Humility from fenrir's terminal; the PWA gives phone access to the local-model lane over tailnet without the desktop app.

### 4.10 Portable leash
`modesty portable <dir>` stamps a self-contained drive (binary + encrypted local `data/` + launchers) so the sovereign workspace travels while inference stays home — i.e., carry sessions/vault/memory to Odin or Zeus while Humility keeps serving from fenrir's 3090.

## 5. Suggested order of attack

1. **Now (idle box):** retarget `phase2_kv_endurance.py` to :8085/Humility/tir-off and run suites A–C → first KV-endurance + agentic pass/fail numbers for Humility on the 3090.
2. **This week:** wire `modesty rsi export` into the inkling2-3090-tuning lane as the continuous measurement source; run the gui_backend_profiler against live :8790 for TTFT/freeze/SSE-rate baselines.
3. **When convenient:** secrets-vault migration for lane tokens (makes RSI exports clean), and the `alias: humility` dual-entry test.
4. **Standing rule:** self_rebuild-style test-gated changes for anything live on fenrir.

## 6. Verified-facts footer

- modesty binary: `/home/nicho/work/modesty/target/release/modesty`, 10,060,048 bytes, built Dec 6.
- modesty.service + modesty-voice (stt/tts) active; `~/.modesty/config.toml` points at :8085 `inkling-unbound-v3.1`, tir_mode off.
- basalt-unbound.service active since 05:09 CET; `/health` → loaded=true, max_context=131072.
- No TIR/kernel_merge symbols in fenrir basalt src/include (sm_86 build f897e08391).
- rsi.db: 23 turns; sessions.db: 41 messages; audit.db hash-chain present.
- Pack: `/home/nicho/models/Inkling-2-Mini-Unbound-v3.1-NVFP4-q8.basalt`, sha256 `4daef293…7301c` (re-verified 2026-12-06).