# Grading rules

A response is **correct** only if every field matches the answer key after the normalization below.
Rules are fixed before the formal runs and applied the same way to every model.

## Reading the response

- The prompt asks for JSON only. The grader also accepts JSON inside a code fence or surrounded by text;
  if several JSON objects appear, the **last** one is graded (the final answer).
- No parseable JSON object → wrong (`UNPARSEABLE`). An empty response → wrong.
- Missing fields count as `null`. Extra fields are ignored.
- `null`, `""`, `"null"`, `"none"`, `"n/a"`, `"unknown"` and `"not stated"` are all treated as null.
- Network errors, rate limits and server errors are **not** scored; they are retried by re-running `run.py`.

## Normalization by field type

| Type | Rule | Example accepted as equal |
|---|---|---|
| Names | Case, punctuation and extra spaces ignored | `"Okafor-Reid"` = `"okafor reid"` |
| Codes (intents, priority, decision, flags, payer, sex, IDs, slot) | Case and surrounding spaces ignored | `"escalate"` = `"ESCALATE"` |
| Phone and health numbers | Digits only (values without digits, such as `MISSING`, compared as codes) | `"(905) 555 0177"` = `"905-555-0177"` |
| Dates | Exact `YYYY-MM-DD` (format given in the prompt) | — |
| Lists (intents, flags, medications, tests) | Order ignored; must be the same set | `["A","B"]` = `["B","A"]` |

## Suite-specific rules

| Suite | Fields | Notes |
|---|---|---|
| Voicemail | intents, caller_name, patient_name, patient_dob, callback_number, medications, priority | Medication names compared as names (case-insensitive). |
| Documents | patient_id, document_type, flags | `"NONE"` and null are treated alike. |
| Authorization | decision, policy_ids | `decision` must match. `policy_ids` must **include** every clause in the key; citing extra clauses is allowed. |
| Forms | 10 requisition fields | Test names: case, spaces and punctuation ignored, and an `"Other:"` prefix is ignored (`"Other: TSH"` = `"TSH"`). The set of tests must match exactly; adding an unrequested test is wrong. |
| Scheduling | result | Slot ID, `NO_SLOT` or `INSUFFICIENT_INFO`. |

`harness/selftest.py` checks that every answer key grades as correct against itself and that changing any
single field makes it wrong.

## Secondary metrics (added Nov 25, 2026, before any test-split results were seen)

These do not change the primary metric above (a case is correct only if every field matches), and
`grade.py` is unchanged. They are computed afterwards from the saved responses by
`harness/field_scores.py`, which imports the JSON extraction and field rules from `grade.py`, and are
reported as secondary results whatever they show.

- **Field-level accuracy:** share of a suite's fields that are correct in one response, using the same
  normalization rules as above, averaged over runs and cases, with a 95% cluster-bootstrap CI over case
  families (as in `summarize.py`). An unparseable or empty response scores 0 on every field. Per-field
  accuracy is also reported.
- **Wrong-patient filings (documents):** responses that give a non-null `patient_id` different from the answer
  key, so the document would be filed to the wrong patient (including when the key says no patient matches).
  A null `patient_id` or an unparseable response is not a wrong-patient filing, because nothing was filed.
  (This metric was pre-registered under a different name and renamed on Nov 27, 2026. The definition is unchanged.)
- **Unparseable rate:** share of responses with no parseable JSON object, reported separately from wrong answers.

Infrastructure errors are excluded, as for the primary metric.

```bash
python harness/field_scores.py            # test split -> results/summary/field_scores.md and CSVs
python harness/field_scores.py --split dev
```
