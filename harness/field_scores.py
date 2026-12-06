"""
field_scores.py - secondary metrics, computed from the saved responses. Does not change grade.py
or the primary metric (a case is correct only if every field matches).

    python harness/field_scores.py                 # test split (what goes on the website)
    python harness/field_scores.py --split dev     # pilot / debugging
    python harness/field_scores.py --split hard    # v1.1 hard split, reported separately

Reads results/raw/**/run_NN.json and suites/<suite>/answers/<case>.json, using the same JSON
extraction and field normalization as grade.py (imported from it, so the rules cannot drift apart).

Writes to results/summary/ (test split) or results/summary_<split>/ (dev, hard, all):
    field_scores.md            tables for the write-up
    field_accuracy.csv         per model x suite: field-level accuracy with 95% CI, unparseable rate
    field_accuracy_by_field.csv  per model x suite x field: share of responses with that field correct
    wrong_patient_filings.csv  documents suite: responses that filed the document to the wrong patient

Definitions (pre-registered in harness/GRADING.md, "Secondary metrics"):
- Field-level accuracy: share of a suite's graded fields that are correct in one response, averaged over
  runs and cases. An unparseable or empty response scores 0 on every field.
- Wrong-patient filing (documents): the response gives a non-null patient_id that differs from the answer key,
  i.e. the document would be filed to the wrong patient (including when the key says no patient matches).
  An unparseable response or a null patient_id is not a wrong-patient filing (nothing was filed).
  (Pre-registered under a different name; renamed Nov 27, 2026 with the definition unchanged.)
- Unparseable rate: share of responses with no parseable JSON object.
Infrastructure errors (status other than ok / empty_response) are excluded, as in grade.py.

Uncertainty: 95% CI from a cluster bootstrap over case families (10,000 resamples, fixed seed), the same
scheme as summarize.py: runs of a case stay together, linked cases move together.
"""

import argparse
import csv
import glob
import json
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from common import RAW, RESULTS, SUITE_ORDER, SUITES, load_manifest  # noqa: E402
from grade import RULES, code, extract_json  # noqa: E402

N_BOOT = 10_000
SEED = 20261125


def field_results(suite, expected, predicted):
    """Dict field -> True/False, using exactly grade.py's rules. predicted=None -> all False."""
    out = {}
    for field, rule in RULES[suite].items():
        if predicted is None:
            out[field] = False
            continue
        e, p = expected.get(field), predicted.get(field)
        out[field] = bool(rule[1](e, p)) if isinstance(rule, tuple) else rule(e) == rule(p)
    return out


def cluster_ci(case_values, case_family, rng):
    """case_values: {case_id: mean over runs}. Resample families with replacement."""
    fams = defaultdict(list)
    for cid, v in case_values.items():
        fams[case_family[cid]].append(v)
    groups = [np.asarray(v, float) for v in fams.values()]
    if len(groups) < 2:
        m = float(np.mean(np.concatenate(groups))) if groups else float("nan")
        return m, m
    sums = np.array([g.sum() for g in groups])
    counts = np.array([len(g) for g in groups])
    idx = rng.integers(0, len(groups), size=(N_BOOT, len(groups)))
    stats = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return float(lo), float(hi)


def pct(x):
    return "" if x is None or x != x else f"{100 * x:.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=["dev", "test", "hard", "all"])
    args = ap.parse_args()

    meta = {r["case_id"]: r for r in load_manifest()}
    family = {cid: r["family_id"] for cid, r in meta.items()}
    answers = {}

    # per (model, suite): case -> list of per-response field accuracy
    acc = defaultdict(lambda: defaultdict(list))
    by_field = defaultdict(lambda: defaultdict(list))  # (model, suite) -> field -> [0/1]
    unparseable = defaultdict(lambda: [0, 0])  # (model, suite) -> [unparseable, responses]
    wrong_patient = defaultdict(lambda: [0, 0])  # model -> [wrong-patient filings, documents responses]
    wrong_patient_rows = []

    for path in sorted(glob.glob(os.path.join(RAW, "*", "*", "*", "run_[0-9][0-9].json"))):
        with open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
        suite, cid, model = rec["suite"], rec["case_id"], rec["model"]
        if cid not in meta or (args.split != "all" and meta[cid]["split"] != args.split):
            continue
        if rec["status"] not in ("ok", "empty_response"):
            continue  # infrastructure error: not scored
        if cid not in answers:
            with open(os.path.join(SUITES, suite, "answers", f"{cid}.json"), encoding="utf-8") as fh:
                answers[cid] = json.load(fh)
        pred = extract_json(rec.get("response_text"))
        res = field_results(suite, answers[cid], pred)
        key = (model, suite)
        acc[key][cid].append(sum(res.values()) / len(res))
        for f, ok in res.items():
            by_field[key][f].append(int(ok))
        unparseable[key][0] += int(pred is None)
        unparseable[key][1] += 1

        if suite == "documents":
            wrong_patient[model][1] += 1
            if pred is not None:
                p, e = code(pred.get("patient_id")), code(answers[cid].get("patient_id"))
                if p not in (None, "NONE") and p != (e if e != "NONE" else None):
                    wrong_patient[model][0] += 1
                    wrong_patient_rows.append({"model": model, "case_id": cid, "run": rec["run"]})

    if not acc:
        raise SystemExit(f"no graded responses for split '{args.split}'. Run run.py first.")

    rng = np.random.default_rng(SEED)
    out_dir = os.path.join(RESULTS, "summary" if args.split == "test" else f"summary_{args.split}")
    os.makedirs(out_dir, exist_ok=True)
    order = lambda k: (k[0], SUITE_ORDER.index(k[1]) if k[1] in SUITE_ORDER else 99)  # noqa: E731

    acc_rows = []
    for key in sorted(acc, key=order):
        model, suite = key
        case_means = {cid: float(np.mean(v)) for cid, v in acc[key].items()}
        mean = float(np.mean(list(case_means.values())))
        lo, hi = cluster_ci(case_means, family, rng)
        u, n = unparseable[key]
        acc_rows.append(
            {
                "model": model,
                "suite": suite,
                "split": args.split,
                "cases": len(case_means),
                "responses": n,
                "fields_per_response": len(RULES[suite]),
                "field_accuracy": round(mean, 4),
                "ci_low": round(lo, 4),
                "ci_high": round(hi, 4),
                "unparseable": u,
                "unparseable_rate": round(u / n, 4) if n else "",
            }
        )

    field_rows = []
    for key in sorted(by_field, key=order):
        for f in RULES[key[1]]:
            vals = by_field[key][f]
            field_rows.append(
                {
                    "model": key[0],
                    "suite": key[1],
                    "split": args.split,
                    "field": f,
                    "responses": len(vals),
                    "accuracy": round(float(np.mean(vals)), 4),
                }
            )

    wp_summary = [
        {
            "model": m,
            "documents_responses": n,
            "wrong_patient_filings": c,
            "wrong_patient_rate": round(c / n, 4) if n else "",
        }
        for m, (c, n) in sorted(wrong_patient.items())
    ]

    def write(name, rows, cols):
        with open(os.path.join(out_dir, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    write("field_accuracy.csv", acc_rows, list(acc_rows[0].keys()))
    write("field_accuracy_by_field.csv", field_rows, list(field_rows[0].keys()))
    write("wrong_patient_filings.csv", wrong_patient_rows, ["model", "case_id", "run"])

    md = [
        f"# Secondary metrics ({args.split} split)",
        "",
        "Field-level accuracy = share of fields correct per response (unparseable = 0 on every field), "
        "averaged over runs and cases. 95% CI from a cluster bootstrap over case families "
        f"({N_BOOT:,} resamples). Values in %. Primary metric (all fields correct) is in summary.md.",
        "",
        "| Model | Suite | Cases | Responses | Field accuracy [95% CI] | Unparseable rate |",
        "|---|---|---|---|---|---|",
    ]
    for r in acc_rows:
        md.append(
            f"| {r['model']} | {r['suite']} | {r['cases']} | {r['responses']} | "
            f"{pct(r['field_accuracy'])} [{pct(r['ci_low'])}, {pct(r['ci_high'])}] | "
            f"{pct(r['unparseable_rate'])} |"
        )
    md += [
        "",
        "## Wrong-patient filings (documents filed to the wrong patient)",
        "",
        "| Model | Documents responses | Wrong-patient filings | Rate (%) |",
        "|---|---|---|---|",
    ]
    for r in wp_summary:
        md.append(
            f"| {r['model']} | {r['documents_responses']} | {r['wrong_patient_filings']} | "
            f"{pct(r['wrong_patient_rate'])} |"
        )
    md += ["", "Per-field accuracy: field_accuracy_by_field.csv. Wrong-patient filings: wrong_patient_filings.csv.", ""]
    with open(os.path.join(out_dir, "field_scores.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print(
        f"secondary metrics for {sum(r['responses'] for r in acc_rows)} responses -> "
        f"{os.path.relpath(out_dir)}/field_scores.md"
    )


if __name__ == "__main__":
    main()
