#### Preamble ####
# Purpose: Shared data loading, labels, formatting and plot theme for the
#   ONMedBench website. Every page sources this file in its setup chunk.
# Inputs: aggregate result files in ../results/summary/ (v1.0 test split),
#   ../results/summary_hard/ (v1.1 hard split), ../results/scores.csv and the
#   added analyses in ../results/baselines/, ../results/posthoc_medication/
#   and ../results/human_baseline/.
#   The default path is relative to website/, where Quarto runs the code.
#   ONMEDBENCH_RESULTS can point to a separate directory of results.
# Outputs: none written; functions and objects only.
# Requires: dplyr, tidyr, readr, ggplot2, scales, knitr.

library(dplyr)
library(tidyr)
library(readr)
library(ggplot2)
library(scales)
library(knitr)

#### Paths ####
results_dir <- Sys.getenv("ONMEDBENCH_RESULTS")
if (!nzchar(results_dir)) results_dir <- Sys.getenv("OFMAT_RESULTS")
if (!nzchar(results_dir)) results_dir <- file.path("..", "results")

summary_dir <- function(split) {
  if (split == "test") {
    file.path(results_dir, "summary")
  } else {
    file.path(results_dir, paste0("summary_", split))
  }
}

#### Display labels ####
# Variable names never appear on the page; these maps turn them into labels.
model_labels <- c(
  "gemini-4-argon" = "Gemini 4 Argon",
  "gemini-4-carbon" = "Gemini 4 Carbon",
  "mimo-v2-6-pro" = "MiMo V2.6 Pro",
  "muse-spark-open" = "Muse Spark Open",
  "inkling" = "Inkling"
)

model_info <- tibble::tribble(
  ~model, ~company, ~openrouter_id, ~price_in, ~price_out,
  "gemini-4-carbon", "Google", "google/gemini-4-carbon", 2.00, 10.00,
  "gemini-4-argon", "Google", "google/gemini-4-argon", 2.00, 10.00,
  "muse-spark-open", "Meta", "meta/muse-spark-open", 1.25, 4.25,
  "mimo-v2-6-pro", "Xiaomi", "xiaomi/mimo-v2.6-pro", 0.387, 0.783,
  "inkling", "Thinking Machines", "thinkingmachines/inkling", 1.00, 4.05
)

suite_labels <- c(
  "voicemail" = "Voicemail",
  "documents" = "Documents",
  "authorization" = "Records release",
  "forms" = "Lab requisition",
  "scheduling" = "Scheduling",
  "ALL" = "All suites"
)

split_labels <- c(
  "test" = "v1.0 test",
  "hard" = "v1.1 hard"
)

field_labels <- c(
  intents = "Intents",
  caller_name = "Caller name",
  patient_name = "Patient name",
  patient_dob = "Date of birth",
  callback_number = "Callback number",
  medications = "Medications",
  priority = "Priority",
  patient_id = "Patient ID",
  document_type = "Document type",
  flags = "Flags",
  decision = "Decision",
  policy_ids = "Policy clauses"
)

# Order models by v1.0 overall pass@1 so every table and figure agrees.
model_order <- c(
  "gemini-4-argon", "gemini-4-carbon", "mimo-v2-6-pro",
  "muse-spark-open", "inkling"
)

label_model <- function(x) {
  factor(model_labels[x], levels = rev(model_labels[model_order]))
}

label_suite <- function(x) {
  factor(suite_labels[x], levels = suite_labels)
}

# Suites as a y axis, first suite at the top.
label_suite_axis <- function(x) {
  factor(suite_labels[x], levels = rev(suite_labels))
}

label_split <- function(x) {
  factor(split_labels[x], levels = split_labels)
}

#### Colours ####
# One design grammar: printed-form ink for structure, ballpoint blue for data.
col_ink <- "#1F2D33"
col_muted <- "#5A6A70"
col_rule <- "#CBD5D4"
col_grid <- "#E4EAE9"
col_pen <- "#2346A0"
col_v10 <- "#8A989D"
split_colours <- c("v1.0 test" = col_v10, "v1.1 hard" = col_pen)

# Ordinal shades for the three medication scoring rules (frozen = darkest).
rule_colours <- c(
  "Frozen rule" = "#0F4A96",
  "A: dose removed" = "#257DE0",
  "B: dose and form removed" = "#84B9F3"
)

# Ordinal ramp for "runs correct out of 5" (0 = lightest, 5 = darkest).
runs_ramp <- c(
  "#84B9F3", "#519CED", "#257DE0", "#1B64BE", "#0F4A96", "#0E3D7E"
)

#### Formatting ####
fmt_pct <- function(x, digits = 1) {
  formatC(100 * x, format = "f", digits = digits)
}

fmt_ci <- function(est, lo, hi, digits = 1) {
  paste0(
    fmt_pct(est, digits), " [", fmt_pct(lo, digits), ", ",
    fmt_pct(hi, digits), "]"
  )
}

# Whole percentage for running text, where "percent" is spelled out: "93".
pct0 <- function(x) {
  fmt_pct(x, 0)
}

# "85 to 93 percent": the range of a set of shares, for running text.
fmt_range <- function(x) {
  paste0(pct0(min(x)), " to ", pct0(max(x)), " percent")
}

# The range of pass@1 across models for one suite and split, for running text.
suite_range <- function(by_suite, suite, split) {
  fmt_range(by_suite$pass1[by_suite$suite == suite & by_suite$split == split])
}

# Display name of a model for running text.
name_model <- function(x) {
  unname(model_labels[x])
}

fmt_int <- function(x) {
  format(x, big.mark = ",", trim = TRUE)
}

fmt_usd <- function(x) {
  paste0("$", formatC(x, format = "f", digits = 2, big.mark = ","))
}

#### Wilson interval ####
# The cluster bootstrap returns a zero-width interval such as [100, 100] when
# every case is solved in every run. For those cells we report the 95% Wilson
# score interval on the number of cases instead (18/18 gives about [82, 100]).
wilson <- function(k, n, z = qnorm(0.975)) {
  p <- k / n
  centre <- (p + z^2 / (2 * n)) / (1 + z^2 / n)
  half <- z * sqrt(p * (1 - p) / n + z^2 / (4 * n^2)) / (1 + z^2 / n)
  tibble(lo = pmax(0, centre - half), hi = pmin(1, centre + half))
}

# Replace degenerate bootstrap intervals (lo == hi at 0 or 1) with Wilson.
fix_degenerate_ci <- function(df, est, lo, hi, n) {
  bad <- df[[lo]] == df[[hi]] & df[[est]] %in% c(0, 1)
  if (any(bad)) {
    w <- wilson(round(df[[est]][bad] * df[[n]][bad]), df[[n]][bad])
    df[[lo]][bad] <- w$lo
    df[[hi]][bad] <- w$hi
  }
  df$wilson <- bad
  df
}

#### Loading ####
read_by_suite <- function(split) {
  read_csv(
    file.path(summary_dir(split), "by_suite.csv"),
    show_col_types = FALSE
  ) |>
    rename(
      pass1 = "pass@1", pass1_lo = "pass@1_lo", pass1_hi = "pass@1_hi",
      passhat5 = "pass^5", passat5 = "pass@5"
    ) |>
    fix_degenerate_ci("pass1", "pass1_lo", "pass1_hi", "cases") |>
    mutate(split = split)
}

read_paired <- function(split) {
  read_csv(
    file.path(summary_dir(split), "paired.csv"),
    show_col_types = FALSE
  ) |>
    rename(diff = "diff_pass@1") |>
    mutate(split = split)
}

read_per_case <- function(split) {
  read_csv(
    file.path(summary_dir(split), "per_case.csv"),
    show_col_types = FALSE
  ) |>
    mutate(split = split)
}

read_field_accuracy <- function(split) {
  read_csv(
    file.path(summary_dir(split), "field_accuracy.csv"),
    show_col_types = FALSE
  )
}

read_field_by_field <- function(split) {
  read_csv(
    file.path(summary_dir(split), "field_accuracy_by_field.csv"),
    show_col_types = FALSE
  )
}

# One row per document response filed to the wrong patient.
read_wrong_patient <- function(split) {
  read_csv(
    file.path(summary_dir(split), "wrong_patient_filings.csv"),
    show_col_types = FALSE
  ) |>
    mutate(split = split)
}

# Simple-rule baselines (harness/baselines.py; added after the results).
read_baselines <- function() {
  read_csv(
    file.path(results_dir, "baselines", "baselines.csv"),
    show_col_types = FALSE
  )
}

# Dose-insensitive medication rescoring (harness/medication_posthoc.py;
# added after the results).
read_medication_posthoc <- function() {
  read_csv(
    file.path(results_dir, "posthoc_medication", "by_model.csv"),
    show_col_types = FALSE
  ) |>
    rename(pass1 = "pass@1")
}

read_medication_errors <- function() {
  read_csv(
    file.path(results_dir, "posthoc_medication", "medication_errors.csv"),
    show_col_types = FALSE
  )
}

# Human baseline: one row per case answered by a volunteer. Voicemail,
# documents and scheduling come from harness/human_scores.py (per_case.csv).
# Records release and lab requisition were collected and scored separately
# (case_scores.csv; see results/human_baseline/README.md).
read_human_cases <- function() {
  human_dir <- file.path(results_dir, "human_baseline")
  as_text <- cols(.default = col_character())
  from_forms <- read_csv(
    file.path(human_dir, "per_case.csv"),
    col_types = as_text
  ) |>
    transmute(
      suite = .data$suite, split = .data$split, case_id = .data$case_id,
      correct = as.integer(.data$correct),
      wrong_fields = coalesce(.data$wrong_fields, ""),
      blank_fields = coalesce(.data$blank_fields, ""),
      seconds = as.numeric(.data$seconds),
      correct_without_payer = NA_integer_
    )
  separate <- read_csv(
    file.path(human_dir, "case_scores.csv"),
    col_types = as_text
  ) |>
    transmute(
      suite = .data$suite, split = .data$split, case_id = .data$case_id,
      correct = as.integer(.data$correct),
      wrong_fields = gsub(",", ";", coalesce(.data$wrong_fields, "")),
      blank_fields = "",
      seconds = NA_real_,
      correct_without_payer = as.integer(.data$correct_excluding_payer)
    )
  bind_rows(from_forms, separate)
}

# pass@1 of each model on a given set of cases (frozen grading).
model_pass1_on <- function(scores, case_ids) {
  scores |>
    filter(.data$case_id %in% case_ids, !is.na(.data$correct)) |>
    group_by(.data$model, .data$suite, .data$split, .data$case_id) |>
    summarise(share = mean(.data$correct), .groups = "drop") |>
    group_by(.data$model, .data$suite, .data$split) |>
    summarise(pass1 = mean(.data$share), .groups = "drop")
}

read_scores <- function() {
  read_csv(file.path(results_dir, "scores.csv"), show_col_types = FALSE)
}

#### Tables ####
# knitr::kable with the site's table class; numbers are right aligned.
site_table <- function(df, align = NULL, ...) {
  if (is.null(align)) {
    align <- c("l", rep("r", ncol(df) - 1))
  }
  kable(df,
    format = "html", align = align, escape = FALSE,
    table.attr = 'class="ofm-table"', ...
  )
}

#### Plot theme ####
theme_ofm <- function(base_size = 11) {
  theme_minimal(base_size = base_size) +
    theme(
      text = element_text(colour = col_ink),
      axis.text = element_text(colour = col_muted),
      axis.title = element_text(colour = col_muted, size = rel(0.9)),
      panel.grid.major.y = element_blank(),
      panel.grid.minor = element_blank(),
      panel.grid.major.x = element_line(colour = col_grid, linewidth = 0.3),
      strip.text = element_text(
        face = "bold", hjust = 0, colour = col_ink, size = rel(0.95)
      ),
      legend.position = "top",
      legend.justification = "left",
      legend.title = element_blank(),
      legend.text = element_text(colour = col_ink),
      plot.background = element_rect(fill = "#FAFBFA", colour = NA),
      plot.margin = margin(4, 8, 4, 4),
      panel.spacing.x = unit(1.1, "lines")
    )
}

# For figures with several panels side by side: each panel is drawn as its
# own white tile with a border and a wider gap, so the right edge of one
# panel cannot be read as part of the next.
theme_tiles <- function() {
  theme(
    panel.background = element_rect(fill = "#FFFFFF", colour = NA),
    panel.border = element_rect(fill = NA, colour = col_rule, linewidth = 0.5),
    panel.spacing.x = unit(1.7, "lines"),
    strip.text = element_text(margin = margin(b = 6))
  )
}

pct_axis <- scale_x_continuous(
  labels = function(x) paste0(x * 100),
  breaks = c(0, 0.5, 1),
  limits = c(0, 1),
  expand = expansion(mult = c(0.02, 0.06))
)
