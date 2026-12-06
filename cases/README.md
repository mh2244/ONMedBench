# Cases: how the benchmark was built

This folder is the source of every case. The benchmark itself is generated from it into `../suites/`
by `tools/release.py`. `case_manifest.csv` records each case's status, author, reviewer and review comments.

## Files

| Path | Contents |
|---|---|
| `case_data/*.json` | **The source of truth.** Every case's inputs and answer key |
| `case_data/prompts/*.txt` | Prompt template for each suite |
| `case_data/schedule.json`, `requests.json` | Scheduling: clinic schedule, and patient requests with hidden constraints |
| `Voicemail/` | Voicemail recordings. Each script in `voicemail.json` was read verbatim, so the script is the transcript |
| `rendered/` | Generated inputs (PDF, PNG, text version), requisition answer keys drawn on the form, and `handwritten/` photos |
| `1_voicemail.md` ... `5_scheduling.md` | Review files: prompt, model input, answer key, coverage and notes for each case |
| `case_manifest.csv` | One row per case: patients, dev/test split, inputs, answer, status (`FINAL`/`DROPPED`), author, reviewer, comments |
| `tools/fill_templates.py` | Fills the real templates with case data; renders PDFs to PNG |
| `tools/build_cases.py` | Rebuilds `rendered/`, the review files and the generated manifest columns |
| `tools/check_schedule.py` | Computes scheduling answers from the hidden constraints |
| `tools/release.py` | Writes `../suites/` from the `FINAL` cases |

## Where each template is used

| Template | Suite | How |
|---|---|---|
| `IPC_PHIPA_request_form.pdf` | Authorization | Access requests (patient, substitute decision-maker, estate trustee, parent) |
| `ON_HealthAtHome_PHIPA_request_form.pdf` | Authorization | Consents to release to a third party (relative, insurer, lawyer, residence) |
| `requisition_form.pdf` | Forms | Ontario Laboratory Requisition; answer keys are drawn on the real form for review |
| `PHQ9-and-GAD7-1.pdf`, `PHQ_9.pdf` | Documents | Completed questionnaires (D06, D12) |
| `MedsCheck_form.png` | Documents | Completed pharmacy MedsCheck record (D20) |

All forms in the authorization suite except A19's were filled in by hand and photographed; A13 reuses A12's
form. D06, D12 and D20 are also handwritten. Other inputs are generated text documents, phone messages and chart extracts.

## Editing a case

1. Edit `case_data/*.json` (never the files in `rendered/`).
2. From this folder: `python tools/build_cases.py --templates ../data/templates`.
   The script keeps the hand-filled manifest columns (`suggested_split`, `status`, `author`, `reviewer`, `comments`).
3. Have someone other than the author review the change and update the manifest.
4. From the repository root: `python cases/tools/release.py`.

## Notes

- The records policy is fictional and simplifies PHIPA.
- v1.0 typed forms carry a small "FICTIONAL TEST DATA - OFMATBench" stamp (that is what models saw in v1.0). Hard-split cases (21–30) have no stamp and no "(fictional)" labels in model-facing text.
- The Ontario Health atHome form carries the organization's logo. Copies completed with fictional patient data may be published as part of this benchmark.
- Grading of the forms suite uses agreed normalization rules (e.g. "Other: TSH" = "TSH"; test order ignored).

## Hard split (v1.1)

Cases numbered 21–30 in each suite are the hard split (`suggested_split = hard` in `case_manifest.csv`). They are in
the same case files and review files as v1.0 and are built by `build_cases.py`.

| Cases | Author | Notes |
|---|---|---|
| V21–V30 | Coco | Audio conditions from `tools/add_noise.py`; drafts and recordings in `hard_split_drafts/` |
| D/A/R/S21–25 | Maggie | D21–D25 use `"pages"` (multi-page documents, `"smudge"`, `"fax"`); D24 and D25 use the fictional templates in `tools/hard_templates.py` |
| D/A/R/S26–30 | Amelia | Same formats as v1.0 |

Handwritten photos follow the v1.0 naming: `<ID>_Hand.JPG`, or `<ID>-<n>_Hand.JPG` for one page or form of several.
Documents marked `"fax"` are degraded at release by `tools/degrade.py`. Release hard cases with
`python tools/release.py --hard-only` (from the repository root: `python cases/tools/release.py --hard-only`).
