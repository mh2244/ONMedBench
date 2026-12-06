# ONMedBench website

Quarto website that presents the benchmark and its results. All tables and figures
are computed at render time from the aggregate files in `../results/` (including
`results/baselines/` and `results/posthoc_medication/`, the analyses added after the results), so they
update when the results change. No case, prompt or answer key is read.

## Render

Requirements: [Quarto](https://quarto.org) 1.8 or later and R with the packages
dplyr, tidyr, readr, ggplot2, scales, knitr and rmarkdown.

From the repository root:

```bash
quarto preview website   # live preview while editing
quarto render website    # builds website/_site/
```

`R/write_packages_bib.R` runs before every render and writes `packages.bib`
(citations for R and the R packages at the installed versions).

## Files

| File | Contents |
|---|---|
| `_quarto.yml` | Site settings, navigation, footer, bibliography |
| `index.qmd` | Introduction: what the benchmark tests, headline figure and main findings |
| `related.qmd` | Background: literature and existing benchmarks, and how each relates to ONMedBench |
| `benchmark.qmd` | Data and methods: suites, case construction, models, evaluation metrics, evaluation schedule |
| `results.qmd` | Results: tables and figures for both splits, baselines, human baseline, reliability, paired differences, secondary metrics, cost |
| `discussion.qmd` | Discussion, limitations and future directions, conclusion |
| `benchcard.qmd` | Bench card and BetterBench checklist |
| `references.qmd` | Software citations and the full reference list |
| `R/helpers.R` | Data loading, display labels, formatting, Wilson intervals, plot theme |
| `assets/theme.scss` | Colours, type and layout |
| `assets/front-desk.svg` | Drawing of the clinic front desk behind the title on the home page (set with `title-block-banner` in `index.qmd`) |
| `references.bib` | Literature, forms, software (R packages go in the generated `packages.bib`) |

## Design rules

- Printed-form grammar: slate ink for structure and text, ballpoint blue (`#2346A0`) for data marks and links,
  pale green-grey (`#EAF1EF`) for section strips, highlighter only for caveats.
- One typeface, Inter: regular weight with tight letter-spacing for titles and headings, bold for labels.
  No all-caps labels.
- Never show a variable name: use the label maps in `R/helpers.R`.
- Percentages with one decimal in tables; whole percentages with "percent" spelled out in running text;
  thousands with commas; every table and figure has a
  caption that explains it without the surrounding text.
- No boxplots.

## Writing rules

- Pages follow the order of a paper: Introduction, Background, Data and methods, Results, Discussion.
- First person plural, past tense for methods and results, short declarative sentences.
- Every number in the running text is computed from `../results/`; do not type results by hand.
