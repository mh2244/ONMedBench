"""
human_packet.py - build answer forms for the human baseline.

    python harness/human_packet.py                                # voicemail, documents, scheduling
    python harness/human_packet.py --suites authorization,forms
    python harness/human_packet.py --suites voicemail --cases V01,V03

For each suite this writes one self-contained HTML file to human_baseline/packets/. A participant opens the
file in a browser, reads the same prompt the models received, answers each case in a form, and downloads a
JSON file of answers. Nothing is installed and nothing is sent anywhere.

The form contains only what a model receives: suites/<suite>/prompt.txt and the files in inputs/<case>/.
Answer keys and reference files are never read. The scheduling JSON is shown as a table per day with the
same slots and fields; audio and images are embedded unchanged.

Default cases (--cases odd): the odd-numbered test and hard cases of each suite, fixed before anyone answered.
Score returned files with harness/human_scores.py.
"""

import argparse
import base64
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, SUITE_ORDER, SUITES, benchmark_version, load_manifest  # noqa: E402

OUT = os.path.join(ROOT, "human_baseline", "packets")
TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "human_form_template.html")
TITLES = {
    "voicemail": "Voicemail",
    "documents": "Incoming documents",
    "authorization": "Records release",
    "forms": "Lab requisition",
    "scheduling": "Scheduling",
}
MIME = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
BLANK = "Leave blank if not stated."
FORM_TESTS = [
    "Glucose (Random)",
    "Glucose (Fasting)",
    "HbA1C",
    "Creatinine (eGFR)",
    "Uric Acid",
    "Sodium",
    "Potassium",
    "ALT",
    "Alk. Phosphatase",
    "Bilirubin",
    "Albumin",
    "Lipid Assessment",
    "Albumin / Creatinine Ratio, Urine",
    "Urinalysis (Chemical)",
    "CBC",
    "Prothrombin Time (INR)",
    "Pregnancy Test (Urine)",
    "Mononucleosis Screen",
    "Rubella",
    "Urine (culture)",
    "Throat (culture)",
]


def field(key, label, kind, **extra):
    return dict(key=key, label=label, type=kind, **extra)


def fields_for(suite, prompt):
    """Form fields for a suite. Every option offered must appear in the prompt, so the form adds no hints."""
    if suite == "voicemail":
        intents = [i.strip() for i in re.search(r"Allowed intents[^:]*:\s*(.+)", prompt).group(1).split(",")]
        fields = [
            field("intents", "Intents", "checks", options=intents, hint="Tick one or more."),
            field("caller_name", "Caller's name", "text", hint=BLANK),
            field("patient_name", "Patient's name", "text", hint=BLANK),
            field("patient_dob", "Patient's date of birth", "text", placeholder="YYYY-MM-DD", hint=BLANK),
            field("callback_number", "Callback number", "text", placeholder="###-###-####", hint=BLANK),
            field("medications", "Medications", "list_text", hint="Separate with commas. Leave blank if none."),
            field("priority", "Priority", "choice", options=["ROUTINE", "ESCALATE"]),
        ]
    elif suite == "documents":
        patients = re.findall(r"^(P\d{3}) \|", prompt, flags=re.M)
        types = re.search(r"document_type:\s*(.+?)\nRespond", prompt, flags=re.S).group(1)
        flags = re.findall(r"^\s*- ([A-Z_]+):", prompt, flags=re.M)
        fields = [
            field("patient_id", "Patient", "select", options=patients + ["NONE"]),
            field("document_type", "Document type", "select", options=[t.strip() for t in types.split(",")]),
            field("flags", "Flags", "checks", options=flags, hint="Tick any that apply. Leave all empty for none."),
        ]
    elif suite == "authorization":
        decisions = re.search(r"Decisions:\s*(.+)", prompt).group(1).split(" | ")
        clauses = re.findall(r"^(R\d)\s", prompt, flags=re.M)
        fields = [
            field("decision", "Decision", "choice", options=[d.strip() for d in decisions]),
            field("policy_ids", "Policy clauses that support the decision", "checks", options=clauses),
        ]
    elif suite == "forms":
        special = "Type MISSING or CONFLICT where the rules call for it."
        fields = [
            field("patient_last_name", "Patient last name", "text", hint=special),
            field("patient_first_names", "Patient first names", "text", hint=special),
            field("health_number", "Health number", "text", hint="10 digits, no spaces. " + special),
            field("version_code", "Version code", "text", hint="2 letters. " + special),
            field("date_of_birth", "Date of birth", "text", placeholder="YYYY-MM-DD", hint=special),
            field("sex", "Sex", "choice", options=["M", "F", "MISSING", "CONFLICT"]),
            field("payer", "Payer", "choice", options=["OHIP_INSURED", "THIRD_PARTY_UNINSURED", "WSIB"]),
            field(
                "tests",
                "Tests ordered",
                "checks_plus",
                options=FORM_TESTS,
                other_hint="Any other test: type its name (separate several with commas). Not Vitamin D or PSA.",
            ),
            field("vitamin_d", "Vitamin D", "choice", options=["INSURED", "UNINSURED", "NOT_ORDERED"]),
            field("psa", "PSA", "choice", options=["INSURED", "UNINSURED", "NOT_ORDERED"]),
        ]
    elif suite == "scheduling":
        fields = [field("result", "Appointment", "slot", special=["NO_SLOT", "INSUFFICIENT_INFO"])]
    else:
        raise SystemExit(f"unknown suite {suite!r}")
    for f in fields:
        for option in f.get("options", []) + f.get("special", []):
            if option not in prompt:
                raise SystemExit(f"{suite}: option {option!r} is not in prompt.txt; update fields_for()")
    return fields


def read_input(path):
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    if name == "schedule.json":
        with open(path, encoding="utf-8") as fh:
            return {"name": name, "kind": "schedule", "data": json.load(fh)}
    if ext in MIME:
        with open(path, "rb") as fh:
            data = base64.b64encode(fh.read()).decode("ascii")
        kind = "audio" if MIME[ext].startswith("audio") else "image"
        return {"name": name, "kind": kind, "data": f"data:{MIME[ext]};base64,{data}"}
    with open(path, encoding="utf-8") as fh:
        return {"name": name, "kind": "text", "data": fh.read()}


def choose_cases(rows, suite, spec):
    reported = [r for r in rows if r["suite"] == suite and r["split"] in ("test", "hard")]
    if spec == "all":
        return reported
    if spec == "odd":
        return [r for r in reported if int(re.sub(r"\D", "", r["case_id"])) % 2 == 1]
    wanted = {c.strip() for c in spec.split(",")}
    return [r for r in reported if r["case_id"] in wanted]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suites", default="voicemail,documents,scheduling", help="comma-separated suites, or 'all'")
    ap.add_argument("--cases", default="odd", help="'odd' (default), 'all', or comma-separated case IDs")
    a = ap.parse_args()
    suites = SUITE_ORDER if a.suites == "all" else [s.strip() for s in a.suites.split(",")]

    with open(TEMPLATE, encoding="utf-8") as fh:
        template = fh.read()
    rows = load_manifest()
    version = benchmark_version()
    os.makedirs(OUT, exist_ok=True)

    for suite in suites:
        with open(os.path.join(SUITES, suite, "prompt.txt"), encoding="utf-8") as fh:
            prompt = fh.read()
        chosen = choose_cases(rows, suite, a.cases)
        if not chosen:
            print(f"{suite}: no matching test or hard cases, skipped")
            continue
        cases = []
        for r in sorted(chosen, key=lambda r: r["case_id"]):
            # the manifest lists exactly the files a model receives for the case
            files = [f.strip() for f in r["inputs"].split("|") if f.strip()]
            cases.append({"id": r["case_id"], "inputs": [read_input(os.path.join(SUITES, f)) for f in files]})
        packet = {
            "suite": suite,
            "title": f"ONMedBench: {TITLES[suite]} ({len(cases)} tasks)",
            "benchmark_version": version,
            "prompt": prompt,
            "fields": fields_for(suite, prompt),
            "cases": cases,
        }
        payload = json.dumps(packet, ensure_ascii=False).replace("</", "<\\/")
        out = os.path.join(OUT, f"ONMedBench_human_{suite}.html")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(template.replace("/*__PACKET_JSON__*/null", payload, 1))
        size = os.path.getsize(out) / 1e6
        ids = ", ".join(c["id"] for c in cases)
        print(f"{suite}: {len(cases)} cases ({ids}) -> {os.path.relpath(out, ROOT)} ({size:.1f} MB)")


if __name__ == "__main__":
    main()
