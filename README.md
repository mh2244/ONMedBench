# ONMedBench

[![checks](https://github.com/mh2244/OFMATBench/actions/workflows/checks.yml/badge.svg)](https://github.com/mh2244/OFMATBench/actions/workflows/checks.yml)

**A benchmark of front-desk and administrative tasks in Ontario family medicine**

ONMedBench was called OFMATBench until December 5, 2026. The repository address, the released files in `suites/`,
the canary string and some file names keep the earlier name, so that the released benchmark stays exactly as the
models saw it.

ONMedBench tests whether AI models can handle front-desk and administrative work in an Ontario
family medicine clinic: listening to voicemails, filing incoming documents, deciding who may receive
health records, filling in lab requisitions and booking appointments.

All patients, staff, clinics and organizations are fictional. Where a task depends on a rule (the records
policy, the lab requisition's insured-test criteria, the booking rules), the rule is given in the prompt, so the
benchmark tests whether a model can *apply* it, not recall it.

## Quick start

Requirements: Python 3.10 or later. Rebuilding cases also needs [ffmpeg](https://ffmpeg.org)
(`brew install ffmpeg` on macOS, `sudo apt install ffmpeg` on Ubuntu). The website needs
[Quarto](https://quarto.org) and R.

```bash
git clone https://github.com/mh2244/OFMATBench.git && cd OFMATBench
pip install -r harness/requirements.txt

python harness/selftest.py      # check the harness against a fake model (free, about 1 minute)
python harness/reproduce.py     # rebuild every result table and figure from the saved responses (free)
quarto preview website          # browse the results website locally
```

To evaluate a model yourself (this costs money):

```bash
cp .env.example .env            # paste your OpenRouter key into .env; never commit it
python harness/run.py --dry-run --split test   # shows how many calls would be made; calls nothing
python harness/run.py --split test             # 90 test cases x 5 runs per model in harness/models.yaml
python harness/grade.py && python harness/summarize.py && python harness/field_scores.py
```

Read `harness/MODELS.md` first: it lists the data rules for anyone running the benchmark, and
`harness/README.md` explains every option.

## Test suites (v1.0)

Five suites of 20 cases each: 2 `dev` cases for debugging the harness and 18 `test` cases for
reported results (90 test cases in total).

| Suite | Task | Model input | Answer |
|---|---|---|---|
| `voicemail` | Understand a patient voicemail | Audio recording (MP3) only | Intents, caller, patient, date of birth, callback number, medications, priority (`ROUTINE`/`ESCALATE`) |
| `documents` | File an incoming document to the right patient | Scanned page or photo of a handwritten form | Patient ID, document type, flags |
| `authorization` | Decide whether to release health records (simplified PHIPA policy) | Filled IPC / Ontario Health atHome forms (typed or handwritten), messages, chart extract | Decision and supporting policy clauses |
| `forms` | Complete an Ontario Laboratory Requisition (4422-84) | Chart extract and physician's order | Field values, including OHIP insured/uninsured choices |
| `scheduling` | Book the earliest valid appointment | Patient request and clinic schedule (JSON) | Slot ID, `NO_SLOT` or `INSUFFICIENT_INFO` |

Real Ontario templates are used where possible: the IPC PHIPA access request form, the Ontario Health
atHome authorization form, the Ontario Laboratory Requisition, the PHQ-9 / GAD-7 and the MedsCheck record.
Each case's author and reviewer are listed in `suites/manifest.csv`.

## Hard split (v1.1)

After v1.0, documents and scheduling were near ceiling for every model. A **hard split** adds 10 cases per suite
(V21–V30, D21–D30, A21–A30, R21–R30, S21–S30) to the same suites, with `suggested_split = hard` and the same prompts
and grading. It is run and reported separately (`python harness/run.py --split hard`, results in
`results/summary_hard/`). Progress and rules: `planning/hard_set_tracker.md`.

## Repository layout

| Folder | Contents |
|---|---|
| `suites/` | **The benchmark.** Generated from `cases/`; do not edit by hand. See `suites/README.md` |
| `cases/` | Source of every case: case data, prompts, recordings, handwritten photos, build tools, review files and `case_manifest.csv` (status, author, reviewer, comments) |
| `data/patients/` | Fictional patient roster (36 patients) and chart rendering |
| `data/templates/` | Blank forms used to build cases (sources and versions in `SOURCES.md`) |
| `references/` | Policy documents the rules were based on (see `SOURCES.md`) |
| `harness/` | Scripts that call models, grade answers, summarize results and reproduce them (see `harness/README.md`) |
| `results/raw/` | Every saved model response, one file per model, case and run |
| `results/summary/`, `results/summary_hard/` | Scores with uncertainty and secondary metrics for the v1.0 test and v1.1 hard splits |
| `results/baselines/`, `results/posthoc_medication/` | Analyses added after the results (`harness/POSTHOC.md`) |
| `human_baseline/` | How the human baseline is collected (`README.md`); the answer forms are generated into `packets/` |
| `website/` | Quarto website that presents the benchmark and results (see `website/README.md`) |
| `planning/` | Decision log (`decisions.md`), hard-split tracker, and early plans in `archive/` |
| `.github/workflows/` | Automatic checks on every push: code style, self-test, reproducibility |

## Rebuilding the benchmark

```bash
pip install pypdf reportlab pypdfium2 pdfplumber Pillow   # ffmpeg must also be installed (see Quick start)
cd cases && python tools/build_cases.py --templates ../data/templates && cd ..
python cases/tools/release.py               # full release
python cases/tools/release.py --hard-only   # add hard-split cases without touching v1.0 files
```

`build_cases.py` renders the case inputs and review files from `cases/case_data/*.json`;
`release.py` writes `suites/` from every case marked `FINAL` in `cases/case_manifest.csv`.
After the benchmark is frozen (tag `v1.0`), cases and prompts are not changed in response to model results.

## Reproducing the results

```bash
pip install -r harness/requirements.txt
python harness/reproduce.py              # add --website to also render the site (needs Quarto and R)
```

`reproduce.py` regenerates every result table and figure from the saved responses in `results/raw/`:
grading, summaries with uncertainty, secondary metrics, and the analyses added after the results
(`harness/POSTHOC.md`). It makes no model calls and needs no API key. All steps use fixed seeds; at the end it
reports whether any data file differs from the saved version. The same check runs on GitHub for every push
and pull request (`.github/workflows/checks.yml`), together with the self-test and the code-style check.

## Code style

Python follows `ruff.toml` (`ruff format .` and `ruff check .`). The website's R code follows the tidyverse style,
checked with `styler::style_dir("website")` and `lintr`.

## Rules

- Never commit API keys. Put them in `.env` (already in `.gitignore`).
- The repository was private while the benchmark was built and was made public on Nov 30, 2026, after all runs.
  The released suites carry a canary string (`suites/README.md`); do not train on them.
- Do not upload or paste any benchmark file (roster, cases, prompts, answer keys) into a chatbot app
  (ChatGPT, Gemini, Claude, etc.). Models see cases only through the API, run by the harness, with tools
  and web search off.
- A model receives only `suites/<suite>/prompt.txt` and the files in `suites/<suite>/inputs/<case>/`.
  `answers/` and `reference/` are never sent.
- The roster's "Edge cases" tab and "Admin notes" column contain answers. Never send them to a model.
- Do not use a model being evaluated to write or check answer keys.

## License

The code and the benchmark files that we wrote are released under the MIT License (see [`LICENSE`](LICENSE)).
The blank forms in `data/templates/` and the Act in `references/` belong to their publishers; their sources are
listed in the `SOURCES.md` file of each folder. Please do not train models on the released suites.

## Use of AI

This covers AI used to build the project. The five models the benchmark evaluates are part of the method and
are listed in `harness/MODELS.md` and on the website. We used AI from November to early December 2026. The following tools
were used interchangeably for all the purposes listed below, which include drafting cases, coding, debugging,
repository work, explanations and writing.

**Tools.**

- Claude Opus 5.5 (`claude-opus-5-5`, released September 22, 2026), through Claude Code (Anthropic's coding
  agent) and in the Claude app, from November to December 2026.
- Claude Fable 5.2 (`claude-fable-5-2`, released November 9, 2026), in the Claude app working as a coding agent
  on the repository, in December 2026.
- GPT-6.1 Sol (`gpt-6.1-sol`, released September 29, 2026), through OpenAI Codex (a coding agent), from November
  to December 2026.
- GPT-6 Astra (`gpt-6-astra`, released September 3, 2026), through the ChatGPT web app, from November to
  December 2026.

The identifiers are the model IDs that Anthropic and OpenAI publish. None of the four has a dated snapshot ID, so
each is given with its release date.

None of these models is among the models evaluated, and none was used to grade model responses; grading is the
deterministic code in `harness/grade.py`.

**Cases.** Claude Opus 5.5 wrote first drafts of the cases from scenarios the team planned together. Each case
was then edited by one team member and reviewed by another who was not its author (`author` and `reviewer`
columns in `cases/case_manifest.csv`). Editing included checking the case against the original idea, varying
the wording and the order in which callers give details, and adding filler words. The voicemails were recorded
and the handwritten forms were filled in by people, not generated.

**Code.** These tools wrote first versions of most scripts and later revisions of them: the case build,
release and fax-degradation tools (`cases/tools/`); the evaluation harness (`harness/`: running models,
grading, summaries with uncertainty, the self-test and reproduction check, field-level scores, the simple-rule
baselines and the dose-insensitive medication rescoring); the GitHub Actions workflows (`checks.yml`,
`website.yml`); and the website's data loading, theme and settings (`website/R/`, `assets/theme.scss`,
`_quarto.yml`). We reviewed, ran, tested and edited all of the code before it was merged.

**Debugging and repository work.** Retrying the API calls that failed when the OpenRouter budget limit was hit,
resolving Git issues and merge conflicts, publishing the website to GitHub Pages, and drafting commit messages
and pull-request descriptions. In December, Claude Fable 5.2 checked the repository and the published website
for leftover items, updated the bench card checklist and this statement, and wrote the human-baseline answer
forms and scoring script (`harness/human_packet.py`, `harness/human_scores.py`).

**Explanations and writing.** Explaining the benchmarks and papers we compared against and the methods we then
chose between (pass@k and pass^k, cluster-bootstrap intervals, the BetterBench checklist); checking that figures,
tables and saved results agree; and drafting this README, the planning notes and this statement. On the website,
Claude assisted in writing the prose of every page, working from our notes and our own drafts of the Introduction,
Background and Discussion pages. We reviewed and edited all drafted prose; the choice of tasks, the scenarios, the
answer keys and the interpretation of the results are ours.

**Figures.** Claude Fable 5.2 drew the illustration of the clinic front desk on the website's home page
(`website/assets/front-desk.svg`) and the memo board that carries the title, as hand-written SVG. The result
figures are drawn by our R code from the files in `results/`.
