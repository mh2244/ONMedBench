"""
human_scores.py - score the human baseline with the same rules as the models.

    python harness/human_scores.py

Reads the answer files that participants download from the forms built by human_packet.py, saved as
results/human_baseline/responses/ONMedBench_human_*.json (or the older OFMATBench prefix), and grades each answer
with the rules in grade.py:
a case is correct only if every field matches. Voicemail answers are also graded with the dose-insensitive
medication rule (rule B in harness/POSTHOC.md), as for the models. The human baseline was collected after the
model results. Other files in results/human_baseline/ (the separately collected records-release and lab
requisition answers and their README) are not read or changed.

Writes to results/human_baseline/:
    per_case.csv      per participant x case: correct, wrong fields (and which of them were left blank),
                      seconds on screen, audio plays
    summary.csv       per participant x suite x split: cases, correct, score, 95% Wilson interval, median seconds
    comparison.csv    per suite x split x rule: mean human score and each model's pass@1 on the same cases
    human_baseline.md the same as tables

With no answer files it writes nothing.
"""

import csv
import glob
import json
import os
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from baselines import wilson  # noqa: E402
from common import RESULTS, ROOT, SUITE_ORDER, SUITES, load_manifest  # noqa: E402
from grade import RULES  # noqa: E402
from medication_posthoc import VARIANTS, grade_with  # noqa: E402

HUMAN = os.path.join(RESULTS, "human_baseline")
RESPONSES = os.path.join(HUMAN, "responses")
FROZEN, LOOSE = "Frozen rule", "B: dose and form removed"
RULE_LABELS = {FROZEN: "frozen", LOOSE: "dose_insensitive"}


def load_key(suite, cid):
    with open(os.path.join(SUITES, suite, "answers", f"{cid}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def model_scores():
    """(rule label, model, case) -> share of runs correct."""
    out = {}
    runs = defaultdict(list)
    with open(os.path.join(RESULTS, "scores.csv"), newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["correct"] != "":
                runs[(r["model"], r["case_id"])].append(int(r["correct"]))
    for (model, cid), v in runs.items():
        out[("frozen", model, cid)] = sum(v) / len(v)
    path = os.path.join(RESULTS, "posthoc_medication", "per_case.csv")
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["rule"] == LOOSE:
                    out[("dose_insensitive", r["model"], r["case_id"])] = int(r["correct"]) / int(r["runs"])
    return out


def main():
    files = sorted(
        path
        for prefix in ("ONMedBench", "OFMATBench")
        for path in glob.glob(os.path.join(RESPONSES, f"{prefix}_human_*.json"))
    )
    if not files:
        print(f"no answer files in {os.path.relpath(RESPONSES, ROOT)}; nothing written")
        return
    meta = {r["case_id"]: r for r in load_manifest()}

    per_case = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
        suite, who = rec["suite"], rec["participant"]
        if suite not in RULES:
            sys.exit(f"{os.path.basename(path)}: unknown suite {suite!r}")
        for cid, entry in sorted(rec["cases"].items()):
            if cid not in meta or meta[cid]["suite"] != suite:
                sys.exit(f"{os.path.basename(path)}: case {cid} is not in suite {suite}")
            key = load_key(suite, cid)
            ok, wrong = grade_with(VARIANTS[FROZEN], suite, key, entry["answer"])
            ok_loose, _ = grade_with(VARIANTS[LOOSE], suite, key, entry["answer"])
            per_case.append(
                {
                    "participant": who,
                    "suite": suite,
                    "split": meta[cid]["split"],
                    "case_id": cid,
                    "correct": int(ok),
                    "correct_dose_insensitive": int(ok_loose),
                    "wrong_fields": ";".join(wrong),
                    "blank_fields": ";".join(f for f in wrong if entry["answer"].get(f) in (None, "", [])),
                    "seconds": entry.get("seconds", ""),
                    "plays": entry.get("plays", "") if suite == "voicemail" else "",
                }
            )

    seen = set()
    for r in per_case:
        k = (r["participant"], r["case_id"])
        if k in seen:
            sys.exit(f"participant {r['participant']} has two answers for {r['case_id']}; keep one file per suite")
        seen.add(k)

    def order(r):
        return (SUITE_ORDER.index(r["suite"]), r["split"] != "test", r["participant"], r["case_id"])

    per_case.sort(key=order)

    summary = []
    groups = defaultdict(list)
    for r in per_case:
        groups[(r["participant"], r["suite"], r["split"])].append(r)
    for (who, suite, split), rows in sorted(groups.items(), key=lambda kv: order(kv[1][0])):
        n, c = len(rows), sum(r["correct"] for r in rows)
        lo, hi = wilson(c, n)
        secs = [r["seconds"] for r in rows if r["seconds"] != ""]
        row = {
            "participant": who,
            "suite": suite,
            "split": split,
            "cases": n,
            "correct": c,
            "score": round(c / n, 4),
            "lo": round(lo, 4),
            "hi": round(hi, 4),
            "correct_dose_insensitive": sum(r["correct_dose_insensitive"] for r in rows)
            if suite == "voicemail"
            else "",
            "median_seconds": statistics.median(secs) if secs else "",
        }
        summary.append(row)

    # humans and models on exactly the cases the humans answered
    models = model_scores()
    model_names = sorted({k[1] for k in models})
    comparison = []
    by_cell = defaultdict(lambda: defaultdict(dict))  # (suite, split) -> participant -> case -> row
    for r in per_case:
        by_cell[(r["suite"], r["split"])][r["participant"]][r["case_id"]] = r
    for (suite, split), people in sorted(
        by_cell.items(), key=lambda kv: (SUITE_ORDER.index(kv[0][0]), kv[0][1] != "test")
    ):
        for rule in ["frozen"] + (["dose_insensitive"] if suite == "voicemail" else []):
            col = "correct" if rule == "frozen" else "correct_dose_insensitive"
            scores = [sum(r[col] for r in cases.values()) / len(cases) for cases in people.values()]
            cases = sorted({c for p in people.values() for c in p})
            row = {
                "suite": suite,
                "split": split,
                "rule": rule,
                "cases": len(cases),
                "participants": len(people),
                "human_mean": round(statistics.mean(scores), 4),
                "human_min": round(min(scores), 4),
                "human_max": round(max(scores), 4),
            }
            for m in model_names:
                vals = [models[(rule, m, c)] for c in cases if (rule, m, c) in models]
                row[m] = round(statistics.mean(vals), 4) if vals else ""
            comparison.append(row)

    def write(name, rows):
        with open(os.path.join(HUMAN, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    write("per_case.csv", per_case)
    write("summary.csv", summary)
    write("comparison.csv", comparison)

    def pct(x):
        return "–" if x == "" else f"{100 * x:.1f}"

    md = [
        "# Human baseline",
        "",
        "Collected after the model results with the forms from `harness/human_packet.py`; graded by "
        "`harness/human_scores.py` with the rules in `harness/GRADING.md`. Score = share of cases with every "
        "field correct. Model columns are pass@1 on the same cases. Values in %.",
        "",
        "| Suite | Split | Rule | Cases | Participants | Human mean (min–max) | " + " | ".join(model_names) + " |",
        "|---|---|---|---|---|---|" + "---|" * len(model_names),
    ]
    for r in comparison:
        humans = f"{pct(r['human_mean'])} ({pct(r['human_min'])}–{pct(r['human_max'])})"
        md.append(
            f"| {r['suite']} | {r['split']} | {r['rule']} | {r['cases']} | {r['participants']} | {humans} | "
            + " | ".join(pct(r[m]) for m in model_names)
            + " |"
        )
    md += [
        "",
        "## By participant",
        "",
        "| Participant | Suite | Split | Correct | Score [95% Wilson] | Median seconds per case |",
        "|---|---|---|---|---|---|",
    ]
    for r in summary:
        md.append(
            f"| {r['participant']} | {r['suite']} | {r['split']} | {r['correct']} of {r['cases']} | "
            f"{pct(r['score'])} [{pct(r['lo'])}, {pct(r['hi'])}] | {r['median_seconds']} |"
        )
    with open(os.path.join(HUMAN, "human_baseline.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    people = len({r["participant"] for r in per_case})
    print(f"scored {len(per_case)} answers from {people} participants -> {os.path.relpath(HUMAN, ROOT)}")


if __name__ == "__main__":
    main()
