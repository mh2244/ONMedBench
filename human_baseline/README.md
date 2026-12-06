# Human baseline

How people do on the same cases the models were given. Collected after the model results; the rules below were
written on Dec 2, 2026, before anyone answered.

Voicemail, documents and scheduling were collected with the forms described here. Records release and lab
requisition were collected separately; those answers and their scoring notes are in
`results/human_baseline/README.md`.

## Steps

1. **Build the answer forms** (one self-contained HTML file per suite, written to `human_baseline/packets/`):

   ```bash
   python harness/human_packet.py                               # voicemail, documents, scheduling
   python harness/human_packet.py --suites authorization,forms  # the other two suites
   ```

2. **Give each participant a code** (`H1`, `H2`, ...) and send them the HTML file for one or more suites.
   Send only the file: the repository is public and contains the answer keys.
3. The participant opens the file in a browser on a computer, enters the code, answers every task and clicks
   **Download my answers**. They send back `ONMedBench_human_<suite>_<code>.json`.
4. **Save the returned files** in `results/human_baseline/responses/` and score them. The scorer also accepts
   exports from forms that used the `OFMATBench_human_` prefix. Keep one file per participant and suite.

   ```bash
   python harness/human_scores.py     # writes results/human_baseline/ (tables and CSVs)
   ```

## Cases

By default the forms hold the **odd-numbered test and hard cases** of each suite. Dev cases are left out because
they are not reported for the models.

| Suite | v1.0 test | v1.1 hard | Total |
|---|---|---|---|
| Voicemail | 9 | 5 | 14 |
| Documents | 9 | 5 | 14 |
| Records release | 9 | 5 | 14 |
| Lab requisition | 8 | 5 | 13 |
| Scheduling | 8 | 5 | 13 |

## What participants see

The same material as the models: the suite's `prompt.txt`, word for word, and the files in `inputs/<case>/`.
The forms never read `answers/` or `reference/`. Participants are asked not to use AI tools or the web.

Differences from the model condition, to state when reporting:

- Participants fill in a form instead of writing JSON. Closed lists (intents, document types, flags, decisions,
  policy clauses, test names) are tick boxes or menus whose options all come from the prompt; names, dates,
  numbers and medications are typed.
- The scheduling JSON is shown as one table per day with the same slots and fields.
- There is no time limit. Participants can replay recordings, zoom images and change earlier answers.
- Participants know they are being compared with AI models.

## Notes on the collected answers

- **Scheduling, participant C1 (Dec 4, 2026):** the form accepts one slot. After starting, the participant asked
  how to answer an annual physical, which takes two consecutive slots, and was told to pick the first slot. The
  prompt does not say this; the models had to infer it from the answer format, which allows one slot ID. The
  participant's comment in the answer file asks for the form to state it.

## What is recorded

Answers, seconds each task was on screen, how many times each recording was played, whether the participant has
worked in a clinic or medical office, and an optional comment. No names: only the participant code.

## Scoring

`harness/human_scores.py` grades with the same code as the models (`harness/GRADING.md`): a case is correct only
if every field matches. Voicemail is also graded with the dose-insensitive medication rule (`harness/POSTHOC.md`).
It reports each participant's score with a 95% Wilson interval, and the models' pass@1 on exactly the cases the
participants answered.
