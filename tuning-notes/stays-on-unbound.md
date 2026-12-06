# Making unbound stay on unbound

Source: `/home/nicho/ObsidianOrSomething/Local Models Only/Wiki/AI Models/Local Profile/tuning-notes/2026-12-05-unbound-stays-on-unbound.md`

## What changed

### 1. Root cause: context ceiling
`basalt-unbound.json` had `max-context: 131072`. Set to **65536**. Backup: `basalt-unbound.json.bak-20261205`.

### 2. Restart policy
`~/.config/systemd/user/basalt-unbound.service`:
- `Restart=on-failure` → **`Restart=always`**
- `RestartSec=10` → **`RestartSec=1`**
- added `StartLimitIntervalSec=0`, `TimeoutStartSec=300`

### 3. Watchdog (wedged-but-alive case)
- `~/.local/bin/basalt-watchdog.sh` — restarts the unit when `GET /v1/models` gives no response. Deliberately ignores "asleep": `idle-unload=1800` is intended.
- `basalt-watchdog.timer` — every 30 s, `OnBootSec=90s`. Enabled.

### 4. Fallback chain: no cloud
`hermes config set fallback_providers '[{"provider":"ollama-local","model":"inkling2-mini-64k"}]'`
Removed `jeff/inkling2-mini` and `nous/deepseek-v4.1-flash-1017`. Chain is now one local entry on the same box. `agent.api_max_retries` 3 → 6.

## Verified
| Test | Result |
|---|---|
| Cold start at 65536 | loaded 17.1 GiB in 6.3 s |
| Small completion | "UNBOUND OK" |
| 43,255-token prompt | OK in 10.2 s, engine stayed active |
| 84k prompt (over 64k ceiling) | clean HTTP error, engine survives |
| `kill -9` main PID | serving again in 5 s |
| Watchdog with unit stopped | detected no-response, restarted, 200 within 18 s |
| E2E via `hermes chat -q` | model=inkling-unbound-v3.1 provider=custom, 2.8 s, no fallback |

## Caveats
- NVML driver mismatch (userspace 595.112 vs kernel 595.99): `nvidia-smi` fails but CUDA still loads. Reboot clears it.
- Hermes still consults the chain after 2 failed transport retries (~8 s).

## Numbers for reference
Unbound at 64k: ~220-260 t/s decode, ~3,600 t/s prefill (warm), 100% prefix-cache hit. Ollama inkling2-mini-64k: ~82 t/s decode.
