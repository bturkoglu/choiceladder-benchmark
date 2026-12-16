# ChoiceLadder: When Do Typed Decision Models Outperform Generative LLMs? An Empirical Benchmark

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25307030.svg)](https://doi.org/10.5281/zenodo.25307030)

Data, code and predictions for the paper of the same title by Bahaeddin Türkoğlu, İbrahim Kök, Ahmed Berat Özer,
Tunç Aşuroğlu and Suat Özdemir (2026). arXiv link: to be added on posting. Archived on Zenodo: version v1.0.0,
https://doi.org/10.5281/zenodo.25307031 (all versions: https://doi.org/10.5281/zenodo.25307030).

A **typed decision model** (also called a System One model or LLM decision model) takes an input and a list of
options chosen by the caller and returns one probability per option, with no text. Examples are Jev (TypeSafe AI),
Gemini Decision 1, the OpenAI Decisions API, Laya, Kev, Decider and Clef.

The repository has two parts: the coded corpus behind the evidence audit, and the ChoiceLadder benchmark.

## Main results

**Evidence audit (704 studies, published by 30 November 2026).** Against the strongest baseline each study tested,
decision models were better in 19.9% of 518 comparisons, mixed in 57.9%, tied in 7.3% and worse in 14.9%. Studies by
a model's own builders reported "better" in 26.5% (n = 226), independent studies in 14.7% (n = 292); adjusted odds
ratio 2.22 [1.21, 4.07]. Studies without a statistical test report "better" more often (adjusted OR 0.36 for studies
with one).

**ChoiceLadder benchmark (8 English classification sets).** On the four Tier 2 sets that no model lists as training
data, four of the five open decision models beat their comparator without decision training by 6 to 14 points.
Against a same-size chat model that writes its answer, the gain at 2B and 4B was not clear, but calls were 3 to 13
times faster. Where labelled data exist, a fine-tuned ModernBERT-large was the most accurate on Tier 1 (81.9% mean).
No model was well calibrated as shipped, and most changed answers when the options were reordered.

## Contents

| Path | What it is |
|---|---|
| `data/studies.csv` | The 704 studies, one row per study: source link, author role, outcome against the strongest baseline the study tested, baseline class, domain, use pattern, access, readout, construction, evaluation checks and failure modes |
| `data/extracts/` | One JSON per coded record (802): structured extraction with page-anchored verbatim quotes |
| `data/coding/` | Second-pass fixed-category codes |
| `data/coder_c/`, `data/code_c_compare.*` | Outcome labels from a second LLM coder (Gemini 4 Neon) on the 619 full-text studies and the comparison with the main coder |
| `data/human_check/` | Agreement between the LLM coding and a blinded human coding of 100 studies (Cohen's kappa) |
| `data/numeric_results/` | Verified benchmark numbers (model, benchmark, metric, setting, value, page, quote) |
| `data/screening_included.json` | The 812 records included after title and abstract screening |
| `data/dedup.json` | Versions, translations and companions merged into one study |
| `data/numbers.json`, `extra.json`, `pairs.json`, `tables.json`, `census.json` | Every number reported in the paper, as produced by the scripts |
| `data/quotecheck.json` | Machine check of every quote against the source text |
| `data/*_SPEC.md`, `data/PROTOCOL.md` | Search protocol, extraction form and coding forms |
| `experiment/` | ChoiceLadder: protocol, item-set builder, runners for open models, hosted services and the supervised reference, analysis scripts and result summaries |
| `checklist/DM-10.md` | DM-10, a ten-item reporting checklist for studies of decision models |
| `figures/` | Figures of the paper with their scripts |
| `scripts/` | Corpus pipeline (fetch, page text, extraction) and analysis scripts |

Raw predictions of every model on every ChoiceLadder item (item ID, gold label, prediction, option probabilities,
time) are in the release asset `choiceladder_predictions_v1.tgz`. They contain no item text; the item sets are
rebuilt from the public datasets with `experiment/make_sets.py`.

## How the corpus was built

arXiv and OpenAlex search up to 30 November 2026: 1,202 records screened, 812 included, 802 coded, 704 studies after
merging duplicates (619 full text, 85 abstract only). Full texts were read by a tool-less LLM reader that filled a fixed
form with verbatim quotes; a script checks every quote against the text. A second LLM coder labelled the outcomes of
all full-text studies, and one of the authors coded a stratified sample of 100 studies blind to the LLM labels.

Full texts and abstracts are not redistributed. To rerun the pipeline, fetch the open full texts with
`scripts/pipeline/fetch.py`, build page text with `topages.py`, then run the extraction and the analysis scripts
(`scripts/analysis/evidence.py` produces `numbers.json`).

## Licence and citation

Code: MIT (`LICENSE`). Data, checklist and figures: CC BY 4.0 (`LICENSE-DATA`). Quotations remain the work of their
authors. Please cite the paper (see `CITATION.cff`).

## Acknowledgement

The numerical calculations reported in this work were partially performed at TUBITAK ULAKBIM, High Performance and
Grid Computing Center (TRUBA resources).

## Corrections

If your study is missing or miscoded, please open an issue with the study link. Corrections are logged and released
in the next version.
