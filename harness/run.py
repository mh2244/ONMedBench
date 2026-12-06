"""
run.py - send benchmark cases to models and save every raw response.

Examples (run from the repository root):
    python harness/run.py --dry-run                         # build every request, call nothing
    python harness/run.py --models model-a --split dev --runs 1
    python harness/run.py --split all --runs 1              # one run of every case, every model
    python harness/run.py --split test                      # formal runs (runs_per_case from models.yaml)

The runner reads ONLY suites/<suite>/prompt.txt and suites/<suite>/inputs/<case>/.
It never opens answers/ or reference/.

Each call is saved to results/raw/<model>/<suite>/<case>/run_NN.json with the response text, usage,
cost (if the provider reports it), latency, timestamps and hashes of the prompt and inputs.
Re-running the same command skips calls that already got an answer and retries infrastructure failures
(network errors, rate limits, server errors),
so an interrupted run can simply be started again.
"""

import argparse
import base64
import datetime as dt
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

sys.path.insert(0, os.path.dirname(__file__))
from common import (
    SUITE_ORDER,
    SUITES,
    benchmark_version,
    can_run,
    load_config,
    load_env,  # noqa: E402
    load_manifest,
    raw_path,
    sha256_file,
)

IMAGE_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529}


def build_content(suite, case_id):
    """The user message: prompt text, then each input file (text inline, images and audio base64)."""
    d = os.path.join(SUITES, suite)
    with open(os.path.join(d, "prompt.txt"), encoding="utf-8") as fh:
        prompt = fh.read()
    content = [{"type": "text", "text": prompt}]
    files = []
    inp = os.path.join(d, "inputs", case_id)
    for name in sorted(os.listdir(inp)):
        p = os.path.join(inp, name)
        ext = os.path.splitext(name)[1].lower()
        files.append({"file": f"{suite}/inputs/{case_id}/{name}", "sha256": sha256_file(p)})
        if ext in (".txt", ".json"):
            with open(p, encoding="utf-8") as fh:
                content.append({"type": "text", "text": f"--- {name} ---\n{fh.read()}"})
        elif ext in IMAGE_MIME:
            with open(p, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode()
            content.append({"type": "text", "text": f"--- {name} (image) ---"})
            content.append({"type": "image_url", "image_url": {"url": f"data:{IMAGE_MIME[ext]};base64,{b64}"}})
        elif ext == ".mp3":
            with open(p, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode()
            content.append({"type": "text", "text": f"--- {name} (audio) ---"})
            content.append({"type": "input_audio", "input_audio": {"data": b64, "format": "mp3"}})
        else:
            raise SystemExit(f"unsupported input file type: {p}")
    return content, files, sha256_file(os.path.join(d, "prompt.txt"))


def call(provider, model, content, defaults):
    body = {
        "model": model["model_id"],
        "messages": [{"role": "user", "content": content}],
        "max_tokens": model.get("max_tokens", defaults.get("max_tokens", 4000)),
    }
    if "temperature" in model:
        body["temperature"] = model["temperature"]
    body.update(provider.get("extra_body") or {})
    key = os.environ.get(provider["api_key_env"])
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    url = provider["base_url"].rstrip("/") + "/chat/completions"
    timeout = model.get("timeout_s", defaults.get("timeout_s", 180))

    attempts, wait = 0, 5
    while True:
        attempts += 1
        t0 = time.time()
        try:
            r = requests.post(url, headers=headers, json=body, timeout=timeout)
            latency = time.time() - t0
            if r.status_code in RETRY_STATUS and attempts < 5:
                time.sleep(wait)
                wait *= 2
                continue
            try:
                data = r.json()
            except ValueError:
                data = {"raw_text": r.text[:2000]}
            return r.status_code, data, latency, attempts, {k: v for k, v in body.items() if k != "messages"}
        except requests.RequestException as e:
            if attempts < 5:
                time.sleep(wait)
                wait *= 2
                continue
            return (
                None,
                {"exception": repr(e)},
                time.time() - t0,
                attempts,
                {k: v for k, v in body.items() if k != "messages"},
            )


def run_one(cfg, model, row, run, lock, counts):
    suite, cid = row["suite"], row["case_id"]
    out = raw_path(model["name"], suite, cid, run)
    content, files, prompt_sha = build_content(suite, cid)
    provider = cfg["providers"][model["provider"]]
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    status, data, latency, attempts, params = call(provider, model, content, cfg.get("defaults", {}))

    rec = {
        "model": model["name"],
        "provider": model["provider"],
        "model_id": model["model_id"],
        "suite": suite,
        "case_id": cid,
        "split": row["split"],
        "run": run,
        "started_utc": started,
        "latency_s": round(latency, 3),
        "attempts": attempts,
        "http_status": status,
        "params": params,
        "benchmark_version": benchmark_version(),
        "prompt_sha256": prompt_sha,
        "inputs": files,
    }
    ok = status == 200 and isinstance(data, dict) and data.get("choices")
    if ok:
        ch = data["choices"][0]
        msg = ch.get("message") or {}
        text = msg.get("content")
        if isinstance(text, list):  # some providers return content parts
            text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
        rec.update(
            status="ok",
            response_text=text or "",
            finish_reason=ch.get("finish_reason"),
            usage=data.get("usage"),
            served_model=data.get("model"),
            served_provider=data.get("provider"),
            response_id=data.get("id"),
        )
        if not (text or "").strip():
            rec["status"] = "empty_response"
    else:
        rec.update(status="infra_error", error=data)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, out)
    with lock:
        counts[rec["status"]] = counts.get(rec["status"], 0) + 1
        done = sum(v for k, v in counts.items() if k != "_total")
        msg = f"[{done}/{counts['_total']}] {model['name']} {cid} run {run}: {rec['status']}"
        if rec["status"] != "ok":
            msg += f" ({status}) {str(rec.get('error', ''))[:200]}"
        print(msg, flush=True)


def already_ok(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh).get("status") in ("ok", "empty_response")  # only infra errors are retried
    except (OSError, ValueError):
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", default="all", help="comma-separated model names from models.yaml, or 'all'")
    ap.add_argument("--suites", default="all", help="comma-separated suites, or 'all'")
    ap.add_argument("--cases", default="", help="comma-separated case IDs (optional)")
    ap.add_argument("--split", default="dev", choices=["dev", "test", "hard", "all"])
    ap.add_argument("--runs", type=int, default=None, help="runs per case (default: runs_per_case in models.yaml)")
    ap.add_argument("--workers", type=int, default=4, help="parallel requests")
    ap.add_argument("--dry-run", action="store_true", help="build requests and report sizes; call nothing")
    ap.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    a = ap.parse_args()

    load_env()
    models_path = os.environ.get("ONMEDBENCH_MODELS") or os.environ.get("OFMAT_MODELS")
    cfg = load_config(models_path) if models_path else load_config()
    runs = a.runs or cfg.get("runs_per_case", 1)
    models = cfg["models"] if a.models == "all" else [m for m in cfg["models"] if m["name"] in a.models.split(",")]
    if not models:
        sys.exit("no matching models in harness/models.yaml")
    suites = SUITE_ORDER if a.suites == "all" else a.suites.split(",")
    rows = [
        r
        for r in load_manifest()
        if r["suite"] in suites
        and (a.split == "all" or r["split"] == a.split)
        and (not a.cases or r["case_id"] in a.cases.split(","))
    ]

    tasks, skipped = [], {}
    for m in models:
        for r in rows:
            if not can_run(m, r["suite"]):
                skipped.setdefault(m["name"], set()).add(r["suite"])
                continue
            for k in range(1, runs + 1):
                if not already_ok(raw_path(m["name"], r["suite"], r["case_id"], k)):
                    tasks.append((m, r, k))
    # order: run 1 of everything first, so a partial job still covers every case
    tasks.sort(key=lambda t: (t[2], t[0]["name"], SUITE_ORDER.index(t[1]["suite"]), t[1]["case_id"]))

    for name, ss in skipped.items():
        print(f"{name}: skipping {', '.join(sorted(ss))} (model lacks audio/vision input)")
    print(
        f"{len(rows)} cases x {len(models)} models x {runs} runs -> {len(tasks)} calls to make "
        f"(already done calls are skipped)"
    )

    if a.dry_run:
        sizes = {}
        for m, r, _ in tasks:
            if (r["suite"], r["case_id"]) not in sizes:
                c, _, _ = build_content(r["suite"], r["case_id"])
                sizes[(r["suite"], r["case_id"])] = len(json.dumps(c))
        if sizes:
            print(
                f"request size: min {min(sizes.values()) / 1e3:.0f} kB, max {max(sizes.values()) / 1e3:.0f} kB "
                f"over {len(sizes)} cases"
            )
        missing = {
            cfg["providers"][m["provider"]]["api_key_env"]
            for m in models
            if not os.environ.get(cfg["providers"][m["provider"]]["api_key_env"])
        }
        if missing:
            print("note: API key not set for", ", ".join(sorted(missing)), "(put it in .env)")
        return

    for m in models:
        env = cfg["providers"][m["provider"]]["api_key_env"]
        if not os.environ.get(env):
            sys.exit(f"{env} is not set. Put it in .env at the repository root (see .env.example).")
        if "TODO" in m["model_id"]:
            sys.exit(f"model {m['name']}: fill in model_id in harness/models.yaml")
    if not tasks:
        print("nothing to do")
        return
    if not a.yes and input(f"Make {len(tasks)} API calls? [y/N] ").strip().lower() != "y":
        return

    lock, counts = threading.Lock(), {"_total": len(tasks)}
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(run_one, cfg, m, r, k, lock, counts) for m, r, k in tasks]
        for f in as_completed(futs):
            f.result()
    counts.pop("_total")
    print("finished:", counts)
    if counts.get("infra_error"):
        print("Some calls failed. Run the same command again to retry only those.")


if __name__ == "__main__":
    main()
