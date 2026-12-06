"""Shared helpers for run.py, grade.py and summarize.py."""

import csv
import hashlib
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SUITES = os.path.join(ROOT, "suites")
RESULTS = os.environ.get("ONMEDBENCH_RESULTS") or os.environ.get("OFMAT_RESULTS") or os.path.join(ROOT, "results")
RAW = os.path.join(RESULTS, "raw")

SUITE_ORDER = ["voicemail", "documents", "authorization", "forms", "scheduling"]
NEEDS = {"voicemail": "audio", "documents": "vision", "authorization": "vision"}  # capability per suite


def load_env(path=os.path.join(ROOT, ".env")):
    """Minimal .env reader: KEY=value lines; does not override variables already set."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_config(path=os.path.join(ROOT, "harness", "models.yaml")):
    import yaml

    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    for m in cfg["models"]:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", m["name"]):
            raise SystemExit(f"model name {m['name']!r}: use only letters, digits, - and _")
        if m["provider"] not in cfg["providers"]:
            raise SystemExit(f"model {m['name']}: unknown provider {m['provider']!r}")
    return cfg


def load_manifest():
    with open(os.path.join(SUITES, "manifest.csv"), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def benchmark_version():
    """Hash of checksums.sha256: identifies the exact suites/ content a run used."""
    return sha256_file(os.path.join(SUITES, "checksums.sha256"))[:16]


def can_run(model, suite):
    need = NEEDS.get(suite)
    return need is None or bool(model.get(need))


def raw_path(model_name, suite, case_id, run):
    return os.path.join(RAW, model_name, suite, case_id, f"run_{run:02d}.json")
