#!/usr/bin/env python3
"""humility_5arm.py — five single-piece adoption benchmarks for Humility (Inkling Unbound v3.1) on fenrir's 3090.

Each arm isolates ONE piece borrowed from Jeff's Modesty repo and measures how it moves the
total, alongside a standard prefill/decode throughput probe so every arm is comparable.

  Arm 0  BASELINE        current state, direct Basalt :8085 — prefill ladder + decode + canary
  Arm 1  KV-FOLD         multi-turn agent session via Modesty gateway :8790; fold/prefix-cache telemetry
  Arm 2  RSI LAYER       same prompts direct-vs-gateway: per-turn overhead of harness+RSI recording,
                         plus export completeness and anomaly tags
  Arm 3  BENCH RETARGET  phase2_kv_endurance retargeted to :8085 / Humility / tir off, modesty-only suite A
  Arm 4  VAULT+REDACTOR  secret vault op latency + redactor scrub microbench
  Arm 5  AUDIT+JOBS      hash-chain verify latency + jobs lease-store read timing

Watchdog between arms: standard decode probe; halts (keeping partial receipts) if decode drops
below 75% of the Arm 0 baseline or system RAM available falls under 500 MiB — the engine is
shared and other people may need it.

Usage:  python3 humility_5arm.py [--out <jsonl>] [--arms 0,1,2,3,4,5]
Receipts append line-by-line so a halted run still leaves real data on disk.
"""
import argparse, json, re, subprocess, sys, time, urllib.request, datetime
from pathlib import Path

DIRECT = "http://127.0.0.1:8085"
GATEWAY = "http://127.0.0.1:8790"
MODEL = "inkling-unbound-v3.1"
MODESTY_BIN = str(Path.home() / "work" / "modesty" / "target" / "release" / "modesty")
HOME = Path.home()

_FILLER_SENT = ("The quick brown fox jumps over the lazy dog while sovereign agents reason locally. ")


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _mem_available_mib():
    try:
        m = re.search(r"MemAvailable:\s+(\d+)\s+kB", Path("/proc/meminfo").read_text())
        return int(m.group(1)) / 1024.0 if m else -1.0
    except Exception:
        return -1.0


def stream_chat(base, payload, timeout=120):
    """OpenAI-compatible streaming chat; records prefill/decode telemetry.

    Basalt emits a role-only delta first, then reasoning_content deltas, then content deltas.
    ttft_signal = first non-empty reasoning/content delta (~prefill complete); decode span is
    measured from there so reasoning tokens count honestly as generated tokens.
    """
    payload = dict(payload)
    payload.setdefault("stream_options", {"include_usage": True})
    body = json.dumps(payload).encode()
    req = urllib.request.Request(base.rstrip("/") + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    ttft_signal = None
    content_deltas = 0
    usage = None
    text_parts = []
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode(errors="ignore").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                d = json.loads(data)
            except Exception:
                continue
            if d.get("usage"):
                usage = d["usage"]
            delta = ((d.get("choices") or [{}])[0]).get("delta") or {}
            if (delta.get("reasoning_content") or delta.get("content")) and ttft_signal is None:
                ttft_signal = time.time() - t0
            ct = delta.get("content")
            if ct:
                content_deltas += 1
                text_parts.append(ct)
    wall = time.time() - t0
    out_tok = (usage or {}).get("completion_tokens") or content_deltas
    prompt_tok = (usage or {}).get("prompt_tokens") or 0
    decode_span = max(wall - (ttft_signal or 0), 1e-6)
    return {
        "wall_s": round(wall, 3),
        "ttft_signal_s": round(ttft_signal, 3) if ttft_signal else None,
        "prompt_tokens": prompt_tok,
        "out_tokens": out_tok,
        "cached_tokens": ((usage or {}).get("prompt_tokens_details") or {}).get("cached_tokens"),
        "prefill_t_s": round(prompt_tok / ttft_signal, 1) if (prompt_tok and ttft_signal) else None,
        "decode_t_s": round(out_tok / decode_span, 1) if out_tok else None,
        "text": "".join(text_parts)[:200],
    }


def build_prompt(target_tokens):
    need_chars = max(40, target_tokens * 4)
    body = (_FILLER_SENT * ((need_chars // len(_FILLER_SENT)) + 1))[:need_chars]
    return body + "\nReply with exactly: OK"


def standard_probe(label, depths=(1000, 27000)):
    """Standard prefill ladder + short-ctx decode + canary. Arm 0 and the watchdog."""
    res = {"arm": label, "ts": _now(), "kind": "standard_probe", "depths": []}
    for depth in depths:
        try:
            r = stream_chat(DIRECT, {"model": MODEL, "stream": True, "temperature": 0.0,
                                     "max_tokens": 16,
                                     "messages": [{"role": "user", "content": build_prompt(depth)}]})
            r["target_depth"] = depth
            res["depths"].append(r)
        except Exception as e:
            res["depths"].append({"target_depth": depth, "error": f"{type(e).__name__}: {e}"})
    try:
        res["decode_arm"] = stream_chat(DIRECT, {"model": MODEL, "stream": True, "temperature": 0.0,
                                                 "max_tokens": 128,
                                                 "messages": [{"role": "user",
                                                               "content": "Count slowly from 1 to 40, one number per line."}]})
    except Exception as e:
        res["decode_arm"] = {"error": f"{type(e).__name__}: {e}"}
    # canary — proper non-stream call. NOTE: this is a thinking model; "Say OK" spends its
    # budget on reasoning_content first, so the token cap must leave room for the reply.
    try:
        body = json.dumps({"model": MODEL, "stream": False, "temperature": 0.0, "max_tokens": 64,
                           "messages": [{"role": "user", "content": "Say OK"}]}).encode()
        req = urllib.request.Request(DIRECT + "/v1/chat/completions", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as rr:
            d = json.load(rr)
        txt = ((d.get("choices") or [{}])[0].get("message") or {}).get("content", "") or ""
        res["canary"] = {"ok": "OK" in txt.upper(), "text": txt[:50]}
    except Exception as e:
        res["canary"] = {"error": str(e)}
    return res


AGENT_PROMPTS = [
    "List the files in ~/work using your tools, then tell me how many entries you see.",
    "Now read the README.md in that directory if it exists and summarize it in one sentence.",
    "Finally, reply with just the word DONE.",
]


def gateway_session(turns):
    """Multi-turn agent session through the Modesty gateway; captures done-trace telemetry."""
    out = {"ts": _now(), "kind": "gateway_session", "turns": []}
    sid = None
    for i in range(min(turns, len(AGENT_PROMPTS))):
        payload = {"message": AGENT_PROMPTS[i]}
        if sid:
            payload["session_id"] = sid
        req = urllib.request.Request(GATEWAY + "/api/chat-stream", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
        t0 = time.time()
        trace, reply_len, events = None, 0, []
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                for raw in r:
                    line = raw.decode(errors="ignore").strip()
                    if not line.startswith("data:"):
                        continue
                    try:
                        ev = json.loads(line[5:].strip())
                    except Exception:
                        continue
                    events.append(ev.get("event"))
                    if ev.get("event") == "done":
                        trace = ev.get("trace") or {}
                        sid = trace.get("session_id") or sid
                        reply_len = len(ev.get("reply") or "")
        except Exception as e:
            out["turns"].append({"turn": i, "error": f"{type(e).__name__}: {e}"})
            continue
        rec = {"turn": i, "wall_s": round(time.time() - t0, 2), "reply_len": reply_len,
               "events": sorted(set(e for e in events if e))}
        if trace:
            for k in ("kv_folds", "kv_tokens_saved", "kv_rollbacks", "decode_tok_s",
                      "prompt_tokens", "completion_tokens", "cached_prompt_tokens",
                      "client_tool_calls", "anomaly_tags"):
                if k in trace:
                    rec[k] = trace[k]
        out["turns"].append(rec)
    return out


def direct_turns(prompts):
    """Same prompts straight at Basalt (no harness) — the cost baseline Arm 2 subtracts."""
    out = {"ts": _now(), "kind": "direct_session", "turns": []}
    for i, p in enumerate(prompts):
        try:
            r = stream_chat(DIRECT, {"model": MODEL, "stream": True, "temperature": 0.0,
                                     "max_tokens": 256, "messages": [{"role": "user", "content": p}]})
            r["turn"] = i
            out["turns"].append(r)
        except Exception as e:
            out["turns"].append({"turn": i, "error": f"{type(e).__name__}: {e}"})
    return out


def arm3_phase2():
    """Retarget phase2_kv_endurance.py to Humility on :8085, tir off, modesty-only suite A.

    The script generates its own TOML with Jeff's hardcoded values, so the retarget patches
    those generated lines too (base_url/model/token-file/tir_mode/system_prompt) plus the
    binary path and the harness loop.
    """
    src = HOME / "work" / "modesty" / "bench" / "phase2_kv_endurance.py"
    dst_dir = HOME / "work" / "unbound-research" / "benchmarks"
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / "phase2_humility.py"
    code = src.read_text()
    subs = [
        ('BASALT_BASE = "http://127.0.0.1:8010"', 'BASALT_BASE = "http://127.0.0.1:8085"'),
        ('str(HOME / "modesty" / "target" / "release" / "modesty")',
         'str(HOME / "work" / "modesty" / "target" / "release" / "modesty")'),
        ('base_url = "http://127.0.0.1:8010/v1"', 'base_url = "http://127.0.0.1:8085/v1"'),
        ('model = "inkling2-mini"', 'model = "inkling-unbound-v3.1"'),
        ('kernel_token_file = "~/model-tests/basalt-inkling-20261121/.tir_kernel_token"\n', ''),
        ('tir_mode = "kernel_merge"', 'tir_mode = "off"'),
        ('for h in ("modesty", "hermes"):', 'for h in ("modesty",):'),
    ]
    for old, new in subs:
        if old not in code:
            return {"arm": "phase2", "ts": _now(), "kind": "bench_retarget",
                    "error": f"retarget anchor missing: {old[:60]!r}"}
        code = code.replace(old, new)
    # TIR-flavoured system prompt -> plain agent prompt (Ampere build has no TIR tools)
    code = re.sub(r'system_prompt = "You are Modesty, an agent harness running[^"]*"',
                  'system_prompt = "You are Modesty, a sovereign agent harness assistant. Use your tools to inspect files and answer."',
                  code)
    dst.write_text(code)
    res = {"arm": "phase2", "ts": _now(), "kind": "bench_retarget", "script": str(dst), "steps": []}
    for action, argv in (("setup", ["setup"]), ("run-A", ["run", "--suites", "A"])):
        try:
            p = subprocess.run([sys.executable, str(dst)] + argv, capture_output=True,
                               text=True, timeout=900, cwd=str(HOME))
            res["steps"].append({"step": action, "rc": p.returncode,
                                 "stdout_tail": p.stdout[-2000:], "stderr_tail": p.stderr[-600:]})
        except Exception as e:
            res["steps"].append({"step": action, "error": f"{type(e).__name__}: {e}"})
    results_json = HOME / "modesty-bench" / "phase2_results.json"
    if results_json.exists():
        try:
            res["results"] = json.loads(results_json.read_text())
        except Exception as e:
            res["results_error"] = str(e)
    return res


def arm4_vault_redactor():
    """Vault op latency + redactor scrub microbench."""
    res = {"arm": "vault", "ts": _now(), "kind": "vault_redactor", "ops": []}
    for args in (["secret", "list"], ["secret", "status"]):
        t0 = time.time()
        try:
            p = subprocess.run([MODESTY_BIN] + args, capture_output=True, text=True, timeout=30)
            res["ops"].append({"op": " ".join(args), "wall_s": round(time.time() - t0, 3),
                               "rc": p.returncode, "out": (p.stdout or p.stderr)[:300]})
        except Exception as e:
            res["ops"].append({"op": " ".join(args), "error": str(e)})
    sample = ("token sk-" + "A" * 40 + " ghpat_" + "B" * 36 + " xoxb-" + "C" * 30 +
              " Bearer " + "D" * 40 + " -----BEGIN RSA PRIVATE KEY-----\n" + "E" * 200)
    pattern = re.compile(r"sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|"
                         r"Bearer\s+[A-Za-z0-9._-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
    reps = 200
    t0 = time.time()
    scrubbed = sample
    for _ in range(reps):
        scrubbed = pattern.sub("[REDACTED]", sample)
    res["redactor_microbench"] = {"reps": reps, "ms_per_scrub": round((time.time() - t0) / reps * 1000, 4),
                                  "sample_len": len(sample), "scrubbed_len": len(scrubbed)}
    return res


def arm5_audit_jobs():
    """Hash-chain verify latency + jobs lease-store read timing via the gateway API."""
    res = {"arm": "audit_jobs", "ts": _now(), "kind": "audit_jobs", "ops": []}
    for path, method in (("/api/audit/verify", "POST"), ("/api/audit?limit=50", "GET")):
        t0 = time.time()
        try:
            req = urllib.request.Request(GATEWAY + path, data=b"{}" if method == "POST" else None,
                                         headers={"Content-Type": "application/json"}, method=method)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode(errors="ignore")
            res["ops"].append({"op": path, "wall_s": round(time.time() - t0, 3), "len": len(body),
                               "head": body[:200]})
        except Exception as e:
            res["ops"].append({"op": path, "error": f"{type(e).__name__}: {e}"})
    t0 = time.time()
    try:
        req = urllib.request.Request(GATEWAY + "/api/jobs", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode(errors="ignore")
        res["ops"].append({"op": "/api/jobs", "wall_s": round(time.time() - t0, 3), "len": len(body)})
    except Exception as e:
        res["ops"].append({"op": "/api/jobs", "error": str(e)})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HOME / "work" / "unbound-research" / "benchmarks" /
                                         f"humility-5arm-{datetime.datetime.now():%Y%m%d-%H%M%S}.jsonl"))
    ap.add_argument("--arms", default="0,1,2,3,4,5")
    args = ap.parse_args()
    arms = set(int(a) for a in args.arms.split(","))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def emit(rec):
        rec["emit_ts"] = _now()
        with open(out_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec)[:400], flush=True)

    baseline_decode = None
    halted = None

    def watchdog(label):
        nonlocal baseline_decode, halted
        mem = _mem_available_mib()
        if 0 <= mem < 500:
            halted = f"RAM available {mem:.0f} MiB < 500 — engine may be needed by others"
            return False
        probe = standard_probe(f"watchdog:{label}", depths=(1000,))
        dec = (probe.get("decode_arm") or {}).get("decode_t_s")
        if baseline_decode and dec and dec < 0.75 * baseline_decode:
            halted = f"decode {dec} t/s < 75% of baseline {baseline_decode} — engine slowing, stopping"
            return False
        return True

    if 0 in arms:
        base = standard_probe("arm0_baseline", depths=(1000, 27000))
        emit(base)
        d = (base.get("decode_arm") or {}).get("decode_t_s")
        if d:
            baseline_decode = d
        emit({"arm": "meta", "ts": _now(), "baseline_decode_t_s": baseline_decode})

    runners = {1: lambda: gateway_session(3),
               2: lambda: {"gateway": gateway_session(3), "direct": direct_turns(AGENT_PROMPTS)},
               3: arm3_phase2, 4: arm4_vault_redactor, 5: arm5_audit_jobs}
    labels = {1: "kv_fold", 2: "rsi_layer", 3: "bench_retarget", 4: "vault_redactor", 5: "audit_jobs"}

    for n in sorted(runners):
        if n not in arms:
            continue
        if halted:
            break
        if not watchdog(labels[n]):
            break
        emit({"arm": labels[n], "ts": _now(), "note": "arm start"})
        try:
            emit(runners[n]())
        except Exception as e:
            emit({"arm": labels[n], "ts": _now(), "error": f"{type(e).__name__}: {e}"})

    if 2 in arms and not halted:
        t0 = time.time()
        export_path = out_path.with_suffix(".rsi.jsonl")
        try:
            p = subprocess.run([MODESTY_BIN, "rsi", "export", str(export_path), "--limit", "200"],
                               capture_output=True, text=True, timeout=60)
            n_lines = sum(1 for _ in open(export_path)) if export_path.exists() else 0
            emit({"arm": "rsi_export", "ts": _now(), "wall_s": round(time.time() - t0, 3),
                  "rc": p.returncode, "lines": n_lines, "stderr": p.stderr[-300:]})
        except Exception as e:
            emit({"arm": "rsi_export", "ts": _now(), "error": str(e)})

    emit({"arm": "summary", "ts": _now(), "out": str(out_path),
          "baseline_decode_t_s": baseline_decode, "halted": halted})
    print(f"\nDONE → {out_path}", flush=True)


if __name__ == "__main__":
    main()