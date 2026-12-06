# basalt-unbound dies restarting at max-context 131072

Source: `/home/nicho/ObsidianOrSomething/Local Models Only/Wiki/AI Models/Local Profile/tuning-notes/2026-12-05-unbound-engine-death-131072-context.md`

## Symptom
At 09:11:49 the basalt serve process logged `stopping (Ctrl+C again to force)` mid-generation and exited with status 0. Unit inactive since; Hermes fell back to jeff/inkling2-mini then nous/deepseek-v4.1-flash.

## Cause
```
basalt: error: RAM ran out loading (1017 MiB free); use --resident-experts or --mmap-experts
basalt: error: inkling2: spill plan: even with every expert in RAM the card is 4627 MiB short (--max-context 131072)
```

## Tuning implication
- 131072 context is not serviceable on fenrir for unbound. Keep max-context at 65536 or lower.
- Free host RAM before restarting: check for a resident Ollama model.
- `idle-unload: 1800` in basalt-unbound.json is consistent with the 30-min note.

## Measured unbound performance before death (journal, 09:08–09:11)
| call | prefill | decode |
|---|---|---|
| 09:08:43 | 33,978 tok @ 4,341 t/s | 154 tok @ 249.7 t/s |
| 09:08:53 | 36,924 tok, 0.8 s (36,610 t/s cached) | 1,622 tok @ 186.4 t/s |
| 09:08:59 | 38,574 tok, 0.1 s cached | 1,249 tok @ 223.0 t/s |
| 09:11:50 | 40,400 tok | 1,984 tok @ 225.3 t/s (end=error) |

Prefix cache hit rate 100% on every call.
