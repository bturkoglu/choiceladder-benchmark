# LLM Decision Models: A Survey — coded corpus, checklist and scripts

Companion repository of the survey *LLM Decision Models: A Survey* (B. Türkoğlu, Ankara University, 2026).

An **LLM decision model** (also called a System One model or typed decision model) takes an input and a list of
options chosen by the caller and returns a probability for each option instead of writing text. Examples include
Jev (TypeSafe AI), Laya, Kev, Clef, OpenAI Decisions, Perplexity Decider, Microsoft-Decision-1 and Gemini Decision 1.

This repository holds the coded evidence behind every count in the survey.

## Contents

| Path | What it is |
|---|---|
| `data/studies.csv` | The 526 decision-model studies (search cut-off 23 Nov 2026), one row per study, with source link, author role, outcome against the strongest baseline the study tested, baseline class, domain, use pattern, access, readout, construction, evaluation checks and failure modes |
| `data/extracts/` | One JSON per coded record (548): structured extraction with page-anchored verbatim quotes |
| `data/coding/` | Second-pass fixed-category codes (domain, use pattern, strongest-baseline class, author role, failure categories, benchmarks) |
| `data/numeric_results/` | Verified benchmark numbers (model, benchmark, metric, setting, value, page, quote) used for matched comparisons |
| `data/dedup.json` | Versions, translations and data companions merged into one study |
| `data/numbers.json`, `extra.json`, `pairs.json`, `tables.json`, `census.json` | All numbers reported in the paper, as produced by the scripts |
| `data/quotecheck.json` | Result of the machine check of every quote against the source text |
| `data/screening_included.json` | The 550 records included after title/abstract screening |
| `data/*_SPEC.md`, `data/PROTOCOL.md` | Search protocol, extraction form and coding forms (the exact instructions given to the LLM reader) |
| `checklist/DM-10.md` | DM-10, a ten-item minimum reporting checklist for decision-model studies |
| `figures/` | Figures of the survey (PDF and PNG) |
| `scripts/` | Pipeline (fetch, page text, extraction), analysis (coding, statistics, matched pairs, tables, bibliography) and figure scripts |

## Main numbers (full-text studies)

- Against the strongest baseline each study tested: decision model better in 19.5% of 410 comparisons, mixed 58.3%,
  tied 6.1%, worse 16.1%.
- Studies by the model's builders: better 26.0%, worse 5.8% (n = 173); independent studies: better 14.8%, worse 23.6%
  (n = 237). Adjusted odds ratio for "better" 2.42 [1.19, 4.91].
- Of studies that measured calibration, 86% (197/228) found miscalibration; of studies that reordered options,
  76% (186/244) found answers that change.

## How the corpus was built

arXiv API and OpenAlex search (14 Sep to 23 Nov 2026) → 602 candidates → 550 included → 548 coded → 526 studies
(487 full text, 39 abstract only). Full texts were read page by page by a tool-less LLM reader that filled a fixed
form with verbatim quotes; a script checks every quote against the text, and unmatched quotes are never used for a
claim. A human re-coding of a stratified sample of 100 studies is in progress; agreement will be added here.

Full texts and abstracts are **not** redistributed. To rerun the pipeline, fetch the open full texts with
`scripts/pipeline/fetch.py` into `lit/pdfs/`, build page text with `topages.py`, then run the extraction and the
analysis scripts (`scripts/analysis/evidence.py` produces `numbers.json`).

## Licence and citation

Code: MIT (`LICENSE`). Data, checklist and figures: CC BY 4.0 (`LICENSE-DATA`). Quotations remain the work of their
authors. Please cite the survey (see `CITATION.cff`); the arXiv identifier will be added on posting.

## Corrections

If your study is missing or miscoded, please open an issue with the study link; corrections are logged and released
in the next version.
