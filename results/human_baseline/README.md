# Human baseline: Authorization and Forms

The [submitted response file](responses/ONMedBench_baseline_responses.json) covers odd-numbered cases in two suites. The submission contains 17 completed test cases and 10 completed hard cases. The three dev cases are blank and excluded.

Benchmark snapshot: `1a904a10f51a0b1c`. Responses were graded using `harness/grade.py` against the released answer keys. See `case_scores.csv` for the submitted and expected values of each mismatched field.

| Split | Suite | Strict | Excluding payer |
|---|---|---:|---:|
| test | authorization | 7/9 | 7/9 |
| test | forms | 0/8 | 8/8 |
| test | all | 7/17 | 15/17 |
| hard | authorization | 2/5 | 2/5 |
| hard | forms | 1/5 | 4/5 |
| hard | all | 3/10 | 6/10 |

In all eight test Forms cases, the answer key expects `OHIP_INSURED`, and the submission uses `MISSING`. The inputs contain no explicit payer, and the prompt supplies no default. The payer-excluded column is a sensitivity analysis. The official answer keys and grader are unchanged.

The answer export does not establish prior exposure, whether help was used, or how long the participant took. Report the result as one submission and document the collection conditions before treating it as an independent baseline.

## Model results on the same cases

Model scores are the mean of per-case accuracy across saved runs. Only runs with matching hashes for the current prompt and all case inputs are eligible. Models appear only where saved runs cover every submitted case in the split. Empty or unparseable outputs count as incorrect under both scoring rules.

| Split | Model | Cases | Runs | Strict | Excluding payer |
|---|---|---:|---:|---:|---:|
| test | gemini-4-argon | 17 | 85 | 100.0% | 100.0% |
| test | gemini-4-carbon | 17 | 85 | 100.0% | 100.0% |
| test | inkling | 17 | 85 | 92.9% | 92.9% |
| test | mimo-v2-6-pro | 17 | 85 | 98.8% | 98.8% |
| test | muse-spark-open | 17 | 85 | 91.8% | 100.0% |
| hard | gemini-4-argon | 10 | 50 | 100.0% | 100.0% |
| hard | gemini-4-carbon | 10 | 50 | 100.0% | 100.0% |
| hard | inkling | 10 | 50 | 68.0% | 68.0% |
| hard | mimo-v2-6-pro | 10 | 50 | 92.0% | 92.0% |
| hard | muse-spark-open | 10 | 50 | 86.0% | 86.0% |
