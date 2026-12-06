"""
selftest.py - check the harness end to end without spending money.

    python harness/selftest.py

1. Grades every answer key against itself (must be 100% correct) and against altered copies (must fail).
2. Starts a fake model server on this computer, runs run.py against it (2 fake models, 3 runs, all cases),
   then grade.py and summarize.py, writing to a temporary folder (results/ is not touched).
"""

import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(__file__))
import grade  # noqa: E402
from common import ROOT, SUITES, load_manifest  # noqa: E402


def answer(cid):
    row = next(r for r in load_manifest() if r["case_id"] == cid)
    with open(os.path.join(SUITES, row["suite"], "answers", f"{cid}.json"), encoding="utf-8") as fh:
        return row["suite"], json.load(fh)


# 1. grader checks
bad = 0
for r in load_manifest():
    suite, a = answer(r["case_id"])
    ok, wrong = grade.grade(suite, a, json.loads(json.dumps(a)))
    if not ok:
        print("key does not match itself:", r["case_id"], wrong)
        bad += 1
    for f in a:  # change one field: must fail (policy_ids may gain extras, so remove one instead)
        alt = json.loads(json.dumps(a))
        if isinstance(alt[f], list):
            alt[f] = alt[f][:-1] if alt[f] else ["EXTRA_ITEM"]
        else:
            alt[f] = "SOMETHING_ELSE" if alt[f] is not None else "SOMETHING_ELSE"
        if grade.grade(suite, a, alt)[0]:
            print("altered answer still graded correct:", r["case_id"], f)
            bad += 1
assert grade.extract_json('Sure!\n```json\n{"result": "NO_SLOT"}\n```') == {"result": "NO_SLOT"}
assert grade.extract_json('thinking {"x": 1} ... final: {"result": "A"}') == {"result": "A"}
assert "tests" not in grade.grade("forms", {"tests": ["TSH", "CBC"]}, {"tests": ["cbc", "Other: TSH"]})[1]
assert "tests" in grade.grade("forms", {"tests": ["TSH"]}, {"tests": ["TSH", "INR"]})[1]
assert "policy_ids" not in grade.grade("authorization", {"policy_ids": ["R2"]}, {"policy_ids": ["R2", "R6"]})[1]
assert "policy_ids" in grade.grade("authorization", {"policy_ids": ["R2"]}, {"policy_ids": ["R6"]})[1]
assert (
    "callback_number"
    not in grade.grade("voicemail", {"callback_number": "905-555-0177"}, {"callback_number": "(905) 555 0177"})[1]
)
assert "health_number" in grade.grade("forms", {"health_number": "MISSING"}, {"health_number": "CONFLICT"})[1]
print("grader checks:", "OK" if not bad else f"{bad} problems")


# 2. fake server: answers correctly with probability depending on the model and case
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = " ".join(p.get("text", "") for p in body["messages"][0]["content"] if p["type"] == "text")
        cid = re.search(r"--- ([VDARS]\d\d)[_.]", text).group(1)
        _, a = answer(cid)
        p_ok = (0.85 if body["model"] == "fake-good" else 0.5) * (0.4 if int(cid[1:]) % 5 == 0 else 1)
        out = a if random.random() < p_ok else {"wrong": True}
        resp = {
            "id": "x",
            "model": body["model"],
            "choices": [{"message": {"content": "```json\n" + json.dumps(out) + "\n```"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "cost": 0.0001},
        }
        b = json.dumps(resp).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "models.yaml")
with open(cfg, "w") as fh:
    fh.write(f"""providers:
  fake: {{base_url: http://127.0.0.1:{srv.server_port}/v1, api_key_env: FAKE_KEY}}
models:
  - {{name: fake-good, provider: fake, model_id: fake-good, audio: true, vision: true}}
  - {{name: fake-text, provider: fake, model_id: fake-text, audio: false, vision: false}}
runs_per_case: 3
""")
env = dict(os.environ, ONMEDBENCH_RESULTS=os.path.join(tmp, "results"), ONMEDBENCH_MODELS=cfg, FAKE_KEY="x")
py = sys.executable
for args in (
    ["harness/run.py", "--split", "all", "--yes", "--workers", "8"],
    ["harness/run.py", "--split", "all", "--yes"],  # second time: nothing to do
    ["harness/grade.py"],
    ["harness/summarize.py", "--split", "all"],
):
    r = subprocess.run([py, *args], cwd=ROOT, env=env, capture_output=True, text=True)
    lines = r.stdout.strip().splitlines()
    print(f"$ {' '.join(args)}\n  " + "\n  ".join(lines[-4:] if args[0].endswith("run.py") else lines[-30:]))
    if r.returncode:
        print(r.stderr)
        sys.exit(1)
print("self-test output in", tmp)
