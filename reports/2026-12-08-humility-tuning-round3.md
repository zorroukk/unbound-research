# Humility tuning round 3 — verification and RTX 3090 memory pass

## Scope
Re-verified the prior tune, freed nonessential RAM consumers (Tailscale preserved), researched Basalt's Inkling-2-Mini architecture/memory behavior and public RTX 3090 local-LLM practices, and tested new engine-memory combinations.

## Correction to prior report
The earlier final config did **not** set `vram-reserve-mib`; it set `ram-reserve-mib=512`. Basalt's Inkling documentation says an unset VRAM reserve defaults to 1 GiB. This distinction materially affects expert placement and speed. The prior claim that the shown config was fully optimal was therefore too strong.

## Research findings
- Basalt's bundled Inkling-2-Mini documentation is the most model-specific source: 24 physical layers / 48 visits, 128 routed experts with top-8 routing, approximately 15.1 GiB resident CUDA weights plus 2.0 GiB RAM, and 32 KiB per position for full-attention KV in fp16.
- `vram-reserve-mib` is a load-time placement promise. Lowering it lets more expert copies remain on the GPU, at the cost of less safety margin for display/other CUDA users.
- Linux minimum supported reserve is 128 MiB; 256 MiB is the general documented minimum. Because this host is a single-purpose 3090 during serving and nonessential consumers were stopped, 128 MiB was tested explicitly.
- Broad public 3090 guidance agrees on maximizing GPU residency, using quantization, one model/card, and leaving some VRAM headroom. Generic llama.cpp guidance is less applicable than Basalt's own Inkling-specific placement documentation.

## RAM cleanup
Stopped nonessential user services/processes: Modesty/STT/TTS, Fenrir Pulse, Syncthing, OpenRGB, VRAM guard, Plasma System Monitor, Evolution factories, Snap desktop integration. Tailscale was left running. Available RAM rose from about 6.5 GiB to about 8.0 GiB; swap remained about 1.3 GiB used.

## New tests
All tests retained: spec=8, grammar=true, kv=fp16, one slot, max-context=131072, idle-unload=0.

### Explicit `vram-reserve-mib=256`
- A: quality 26/28, agentic 10/13; tg128 174.3, tg256 189.0; pp8192 4247.3, pp32768 3785.1
- B: quality 26/28, agentic 13/13; tg128 178.6, tg256 186.7; pp8192 4238.0, pp32768 3780.7

### Explicit `vram-reserve-mib=128`
- A: quality 26/28, agentic 10/13; tg128 195.3, tg256 209.4; pp8192 4335.4, pp32768 3811.3
- B: quality 26/28, agentic 13/13; tg128 197.7, tg256 159.2; pp8192 4207.4, pp32768 3736.4

The B tg256 point is noisy/outlying, but A shows clear gains and quality/agentic scores are unchanged. Compared with the preceding explicit-256 A run, 128 improved tg128 12.0%, tg256 10.8%, pp8192 2.1%, and pp32768 0.7%. Compared with the prior round's nominal final A, pp8192 improved roughly 9.8% and pp32768 7.6%; absolute comparisons across runs remain environment-sensitive.

### `prompt-cache=0` plus VRAM reserve 128
- A: quality 25/28, agentic 10/13; tg128 174.3, tg256 192.6; pp8192 4220.7, pp32768 3732.7

Rejected: slower and quality dropped by one point. Prompt cache restored to its default.

## Final live tune
```json
{
  "ram-reserve-mib": 512,
  "vram-reserve-mib": 128,
  "grammar": true,
  "spec": 8,
  "kv": "fp16"
}
```
Model entry remains max-context 131072, idle-unload 0, fit-max-tokens true, one slot.

Health verified after final restart: status ok, loaded true, max_context 131072.

## Caveat
128 MiB is the fastest tested setting but the least conservative supported Linux reserve. It is appropriate while the 3090 is dedicated to Humility. If other CUDA or heavy display workloads run concurrently, use 256 MiB instead. A reboot remains advisable to repair the NVIDIA userspace/kernel mismatch and clear swap before quoting stable absolute throughput.

## Artifacts
- `~/work/basalt-bench/results/vramreserve256_{A,B}_run1.json`
- `~/work/basalt-bench/results/vramreserve128_{A,B}_run1.json`
- `~/work/basalt-bench/results/promptcache0-vram128_A_run1.json`
- Backup: `~/work/basalt/basalt-unbound.json.bak-20261208-pre-vram-reserve`
