# Harness

Scripts that send the benchmark to models, grade the answers and summarize the results with uncertainty.
Run everything from the **repository root**.

| File | What it does |
|---|---|
| `models.yaml` | Which models to run, through which provider, and how many runs per case |
| `MODELS.md` | **Read first.** Why these five models, and the data rules everyone running the benchmark must follow |
| `run.py` | Sends `suites/<suite>/prompt.txt` plus the files in `suites/<suite>/inputs/<case>/` to each model; saves every raw response to `results/raw/`. Never reads `answers/` or `reference/` |
| `grade.py` | Compares saved responses with `suites/<suite>/answers/`; writes `results/scores.csv`. Rules: `GRADING.md` |
| `summarize.py` | pass@1 with 95% cluster-bootstrap CIs, pass^k / pass@k, per-case distributions, paired model comparisons, cost → `results/summary/` |
| `field_scores.py` | Secondary metrics (field-level accuracy, wrong-patient filings, unparseable rate) → `results/summary/field_scores.md`. Pre-registered in `GRADING.md`; does not change the primary grading |
| `selftest.py` | Checks the whole pipeline against a fake local model. Costs nothing |
| `reproduce.py` | Regenerates every result file from `results/raw/` in one command; `--check` fails if anything differs (used by CI) |
| `baselines.py` | Simple-rule baselines (most common answer, first open slot, random choice) → `results/baselines/`. Added after the results |
| `medication_posthoc.py` | Rescores voicemail medications without doses → `results/posthoc_medication/`. Added after the results |
| `human_packet.py` | Builds the human-baseline answer forms (one HTML file per suite) from `human_form_template.html` → `human_baseline/packets/` |
| `human_scores.py` | Grades returned human answers (`results/human_baseline/responses/`) with the same rules as the models → `results/human_baseline/` |
| `POSTHOC.md` | The rules for the analyses added after the results (baselines, medication rescoring, human baseline), written before they were run |
| `render_chart.py` | Renders EHR-style chart images from the patient roster (used while building cases) |

## One-time setup

```bash
pip install -r harness/requirements.txt
cp .env.example .env        # then open .env and paste your API keys
python harness/selftest.py  # should end with the results table of two fake models
```

Fill in `harness/models.yaml`: the exact model ID from OpenRouter or OpenCode, and whether the model accepts
audio (needed for voicemail) and images (needed for documents and authorization). Models without audio or image
input skip those suites; skipped suites are never scored as wrong.

API calls use the providers' plain chat-completions endpoints, with **no tools and no web search**.
Do not use the OpenCode agent app to run the benchmark: it adds its own instructions and can read the repository.

## Running

```bash
python harness/run.py --dry-run --split all            # how many calls, request sizes; calls nothing
python harness/run.py --split dev --runs 1             # pilot: the 10 dev cases, once per model
python harness/grade.py && python harness/summarize.py --split dev
python harness/run.py --split all --runs 1             # one run of every case (150 cases) per model
python harness/run.py --split test                     # formal runs: runs_per_case (5) from models.yaml
python harness/grade.py && python harness/summarize.py # results on the 90 test cases
python harness/run.py --split hard                     # v1.1 hard split only (v1.0 results are kept)
python harness/grade.py && python harness/summarize.py --split hard && python harness/field_scores.py --split hard
                                                       # hard-split results -> results/summary_hard/
```

- `run.py` asks for confirmation before spending money (`--yes` skips the question).
- It is safe to stop and restart. Calls that already have an answer are skipped and failed calls are retried,
  so asking for `--runs 15` after `--runs 1` adds runs 2–15.
- Run 1 of every case is done before run 2 of any case, so a partial job still covers every case.
- Useful options: `--models a,b`, `--suites voicemail,forms`, `--cases V01,V02`, `--workers 4` (parallel calls;
  lower it if you hit rate limits).
- `ONMEDBENCH_MODELS` selects an alternate model YAML file. `ONMEDBENCH_RESULTS` selects the results directory
  for the runner, graders and website. Export it in your shell with an absolute path when running across tools.
  The earlier `OFMAT_MODELS` and `OFMAT_RESULTS` names are accepted as fallbacks.

## What gets saved

`results/raw/<model>/<suite>/<case>/run_NN.json`: response text, finish reason, token usage, cost (when the
provider reports it), latency, UTC timestamp, the exact request settings, the model and provider that served
the call, and SHA-256 hashes of the prompt and of every input file, plus `benchmark_version` (hash of
`suites/checksums.sha256`). The base64 images and audio are not stored.

## Settings to record on the website

- Exact model IDs and providers, and the dates of the runs.
- Temperature: by default none is sent, so each provider's default sampling is used. That is intended. Repeated
  runs are meant to show how much answers vary, which temperature 0 would hide.
- `max_tokens` (default 4000) and the number of runs per case.
