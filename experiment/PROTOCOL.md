# Independent evaluation of open LLM decision models — protocol v1.0 (FROZEN 2026-11-24, before any test prediction)

Purpose: an independent, same-protocol check of open decision models on DM-10 items the corpus rarely reports
(label-probability baseline, calibration, option-order flips, declared training overlap, latency). For survey v2.
Rules: frozen by a dated git commit before any test-set prediction is read; later changes are dated amendments, marked
if written after results were seen. Conflict of interest: the evaluators are the survey's author(s); they built none of
the models. v0.2 follows reviews by Claude Fable 5.2 and Gemini 4 Neon (review/).

## Models and declared comparators (exact Hugging Face revisions pinned at freeze)
| Decision model | Architecture | Primary comparator (same backbone family/size, no decision training) |
|---|---|---|
| Kev-0.8B (jaredpalmer/kev-0.8b, LoRA) | Qwen3.5-0.8B-Base | Qwen3.5-0.8B (Base and Instruct, thinking off), label-string scoring |
| Kev-4B (jaredpalmer/kev-4b, LoRA) | Qwen3.5-4B-Base | Qwen3.5-4B (Base and Instruct), label-string scoring |
| Decider-2B (Mapika/decider-2b) | Qwen3.5-2B-Base | Qwen3.5-2B (Base and Instruct), label-string scoring |
| Laya (convaiinnovations/laya) | ModernBERT-large encoder | zero-shot NLI encoder MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli |
| Beveridge-Large-C | ModernBERT-large encoder | same zero-shot NLI encoder |
Each decision model runs through its own released code at default settings. Reproduction rule: a model that cannot be
run from its released code within 4 working hours is reported as "not reproducible at default settings".
Supervised reference (not a competitor): ModernBERT-large fine-tuned on the train split (fixed recipe, 3 seeds), only
for Tier 1 sets with a train split. 27B models are out of scope (separate addendum if an A100 becomes available).

## Label-probability readout (Baseline A), fixed before running
Score every option by the length-normalized log-probability of its full label string after a fixed prompt
("Text: ... / Question: ... / Answer:"); softmax over options gives probabilities. Same option definitions as given to
the decision models. One prompt template, chosen on train-split items only (Tier 1) and frozen. Works for any number of
options (no letters).

## Data (500 items per set, stratified by label, fixed seed; dataset revisions pinned)
Tier 1, popular, with declared overlap for some models (model cards: Kev trained on banking77; Decider on train splits of
CLINC150/BoolQ/ARC): BANKING77 (77 labels), SST-5 (5), BoolQ (2), AG News (4). CLINC150 dropped (150 labels, context limits).
Tier 2, no declared overlap (checked against each card and released mixture before freeze):
- arXiv-fresh (built by us): abstracts first posted after 23 Nov 2026, label = primary category among 8 fixed categories
  (overlap impossible by date).
- WildFrame sentiment (gililior/WildFrame, 2025).
- IntentGrasp Gem Set (yuweiyin/IntentGrasp, 2026), excluding any items derived from BANKING77, CLINC or MASSIVE.
- BRIGHTER English emotion (brighter-dataset/BRIGHTER-emotion-categories, 2025), single-label items only.
Near-duplicate check of Tier 2 test items against Tier 1 train splits (MinHash, threshold fixed in advance).
Inputs longer than a model's context are flagged and reported, never silently truncated.

## Measurements
1. Accuracy and macro-F1 (hierarchical bootstrap: items within datasets, 2,000 resamples).
2. Calibration from the model's own option probabilities (no temperature fitting by us): NLL, multi-class Brier,
   ECE with 10 equal-mass bins; "n/a" when released code returns only a label.
3. Option-order flips: 3 seeded permutations on a 250-item stratified subset per set.
4. Label-name swap: neutral codes with the same definitions, one set per tier, 250 items.
5. Latency: median and p95 per decision at batch 1 after warm-up, on one stated GPU (lab machine; not on Colab).

## Endpoints
Primary: macro-average over Tier 2 sets of (decision model accuracy minus its primary comparator), with hierarchical
bootstrap 95% interval; smallest difference of interest 2 points.
Secondary: declared-overlap advantage as a difference-in-differences, (DM minus comparator) on Tier 1 minus the same on
Tier 2; within-BANKING77 contrast of Kev (declared training) vs Decider/Laya; calibration; flip rate; latency.

## Reporting
Per-model, per-dataset tables; all prompts, option definitions, raw probabilities and per-item outputs released in the
repository. Results enter survey v2 as an "independent check" subsection with one table; v1 is posted without them.
Optional before running: send the frozen protocol to the five builders for comment (needs author approval).

## v1.0 additions after stage 0 (smoke test on train items only; see stage0_result.md)
Pinned revisions: see pins.txt (Hugging Face model and dataset SHAs; kev repository commit). Kev-4B is run like Kev-0.8B.
Primary comparators used: Kev-0.8B -> Qwen3.5-0.8B(-Base); Kev-4B -> Qwen3.5-4B(-Base); Decider-2B -> Qwen3.5-2B(-Base);
Laya, Beveridge -> DeBERTa-v3-large NLI zero-shot (hypothesis "This example is about {option}.").
Exact data mappings:
- BANKING77: test split, 77 intents (underscores -> spaces). SST-5: test, 5 labels (very negative ... very positive).
- BoolQ: validation split; state = passage, question = the BoolQ question; options yes/no. AG News: test, 4 labels.
- WildFrame: reframed_sentence with majority_sentiment, majority_confidence >= 0.8; options = observed sentiment labels.
- IntentGrasp: config 'gem', split test; intent_type single only; exclude original_task containing banking, clinc, massive
  or hwu; options = the item's own options; gold = answer_index[0].
- BRIGHTER: config eng, test; single-emotion items only (exactly one of anger, fear, joy, sadness, surprise = 1);
  options = these five.
- arXiv-fresh: arXiv API, submittedDate from 2026-11-24 00:00 UTC; primary category in {cs.CV, cs.CL, cs.RO, cs.CR,
  quant-ph, astro-ph.GA, math.OC, cond-mat.mtrl-sci}; state = title + abstract; options = category names in words.
Sampling: up to 500 items per set, stratified by label, seed 20261124; option order for headline accuracy = dataset
order (alphabetical for arXiv-fresh); permutations use seeds 1, 2, 3 on a 250-item stratified subset.
Instruction text (same for all models): "Which option best describes the text?" except BoolQ (its question).
Hardware: one A100 or L4 for all reported latency (warm-up 20 calls); accuracy runs may use any GPU (logged).
Outputs: per item, per model: probabilities over options, chosen option, latency, model revision, GPU name.

## Amendment A1 (2026-12-01, before any test-set prediction; stage 1 had never been executed)
Reason: the Colab stage-1 cell was pasted but never run (checked in the notebook on 2026-12-01); no test predictions exist.
1. Hardware: all stage-1 runs (accuracy and latency) on one machine: lab PC with NVIDIA RTX 5090 32 GB (driver 610.88),
   Ryzen 9 9950X, WSL2 Ubuntu 24.04, with no other job running on the machine. This resolves the conflict between
   "Measurements 5" (lab machine, not Colab) and "Hardware" (A100 or L4); the lab machine wording is kept.
2. Pinned revisions are enforced: every model and dataset in pins.txt is downloaded at its pinned SHA before the run and the
   run is offline (HF_HUB_OFFLINE=1) with the local cache resolving each repo to that SHA. The v1.0 runner loaded models at
   their current revision; this is corrected, nothing else in the method changes.
3. Latency warm-up as written in "Hardware" (20 calls, not recorded) is now implemented in the runner before each main pass.
4. arXiv-fresh keeps its start date (2026-11-24 00:00 UTC); the query is run once on the run day and the fetched items are
   saved in sets.json before any model sees them.

## Amendment A2 (2026-12-01, before any test-set prediction)
After an external review of the design (advisors/strategy/neon.md) two secondary arms are added. The primary endpoint,
datasets, items, decision models and primary comparators are unchanged.
1. Generative arm: each Qwen3.5 instruct model (0.8B, 2B, 4B) also answers by greedy text generation (chat template,
   thinking off, at most 24 new tokens, instruction "Answer with exactly one option from the list and nothing else.").
   The text is mapped to an option by exact match after normalisation, otherwise by the single longest option named in
   the text; anything else counts as invalid and wrong. Reported: accuracy, share of valid answers, latency. Main pass
   only (no permutations, no label swap).
2. Calibration-fit pass: every model is also run on 300 stratified train items of each Tier 1 set (seed 20261137,
   saved in calib_sets.json). They are used only for a secondary analysis: one temperature per model, fitted on these
   1,200 items by minimising NLL and applied to the model's stored probabilities on all eight test sets. Measure 2
   (calibration as shipped, no fitting by us) stays the headline calibration result; temperature-scaled results are
   reported next to it. Kev and Decider declare training on some of these train sets, so their fitted temperatures are
   a sensitivity result only.
3. Hosted decision APIs (for example Gemini Decision 1, Jev, OpenAI Decisions API) may be added on the same saved items
   as an extra arm if the author obtains access; that needs its own dated amendment before any call is made.

## Amendment A3 (2026-12-01, before any dataset item was sent to a hosted model)
The author obtained API access to TypeSafe Jev on 1 Dec 2026, so the hosted arm announced in A2.3 is added.
1. Model: Jev through the public API, versioned ID jev-1.14.0 (not the alias jev-latest); the model ID returned with
   each response is logged. One call with a made-up sentence was made on 1 Dec to check access.
2. Items and passes: exactly the items saved by the lab run (sets.json, calib_sets.json): main pass, three option
   permutations on the same 250-item subsets, label-name swap on SST-5 and BRIGHTER, calibration-fit items. Same
   instruction text; each option is passed with its own name as description (the call shape used for Kev).
   The runner is first tried on a few train items (the lab smoke-test items), never on test items.
3. Role in the analysis: Jev is closed. It has no same-backbone comparator and its training data is not declared, so
   it is reported next to the open models as a reference point. The primary endpoint (open decision models minus their
   base LLMs on Tier 2) is unchanged, and Tier 1 results for Jev carry no statement about training overlap.
4. Latency: API round-trip time from the author's machine, main pass sent one request at a time. It is reported
   separately and is not comparable with the local GPU latency.
5. Spend cap: USD 2 at the published price of USD 0.042 per million input tokens; the runner stops at the cap.
   Runner: experiment/stage1_api.py.
6. Other hosted services (OpenAI Decisions API, Gemini Decision 1) may be added under the same rules, each with a dated
   note here before its first call.
7. Lab environment note: python3-dev was installed in the lab WSL on 1 Dec after the smoke test showed that Decider's
   Triton kernels could not be compiled without Python.h and fell back to CPU code. Smoke mode of the lab runner now
   uses train items only (calibration-fit items of Tier 1), so no test item is predicted before the real run.

Note to A3 (2026-12-01, before any test item was sent to Gemini): Gemini Decision 1 is added under A3.6. Model
gemini-decision-1 through the Gemini Decisions API (v1beta/decisions), free-tier key, paced under 50,000 input tokens per
minute; same items and passes; each option passed as a criterion with its own name as description. Before this note,
three probe requests with one made-up sentence were sent to find the request format (two were rejected) and the runner was
tried on three train items per Tier 1 set. The API returns no model version, so the call date is logged. Published price
USD 0.10 per million input tokens; spend cap USD 2.
Runner fix on the same day (no test prediction existed): the base-LLM label scoring now applies the output layer only at the
option-token positions, because the full batch x length x vocabulary tensor did not fit in GPU memory for 77 options. The
scores are the same quantity; a self-check at model load compares both computations and stops the run if they differ.
Addition (2026-12-01, still before any test item was sent to Gemini): the author supplied a paid-tier key (Tier 1) for the
Gemini arm, so the run uses that key instead of the free tier and is not held to 50,000 tokens per minute. Nothing else
changes. One call with a made-up sentence checked the key.

Note to A3 (2026-12-01, before any test item was sent to OpenAI): the OpenAI Decisions API is added under A3.6. Model
gpt-6-luna (the only model the endpoint supports; the model name returned with each response is logged) through
POST /v1/decisions; same items and passes; options are sent as choices with the option name as value and no description,
and in the label-name swap the neutral code is the value and the original name is the description. One call with a made-up
sentence checked the key. Published price USD 0.10 per million input tokens; spend cap USD 2.
Analysis rule fixed at the same time (no test prediction existed for any model): the hosted services return rounded
probabilities that can be exactly zero, so for NLL every model's probabilities are clipped below at 0.0001 and renormalised;
Brier score and ECE use the returned values unchanged.

Note (2026-12-01, about 16:10 +03, before any test-set prediction): the lab machine dropped off the network during the
smoke test. So that the hosted arms do not depend on it, the item sets are built once on the author's machine with the
same code and pins (experiment/make_sets.py) and saved (sets.json, calib_sets.json, sets_meta.json). The lab runner now
reads these files instead of building its own, so every arm sees identical items. One conservative filter is added to
arXiv-fresh at this point: records that carry a journal reference or a DOI in their arXiv metadata are skipped, because
their text may have been public before the cut-off date; the number skipped is saved in sets_meta.json.
The item sets were built at 16:15 +03 on 1 Dec 2026: 3,896 test items (500 per set, 396 for IntentGrasp) and 1,200
calibration-fit items; arXiv-fresh holds 500 abstracts first submitted 24-30 Nov 2026 (29 records with a journal
reference or DOI skipped). File hashes are in sets_meta.json. The lab machine is shared: its owner started other GPU work
on it at 16:09, so the lab run waits until the machine is free again (A1: no other job during the run).

Note (2026-12-01, about 16:30 +03): gpt-6-luna returned a refusal instead of an answer for a few harmless BANKING77 items (6 of
the first 1,550 requests), which the runner had treated as a failed request. Rule written at this point, after those
refusals and the first hosted accuracy figures had been seen: a refusal is recorded as a refusal, counts as a wrong answer
in accuracy, is left out of the calibration measures, and the refusal rate is reported per model and set. This follows the
rule fixed in A2 for the generative arm (an invalid answer is wrong). The runner no longer retries refusals.

## Amendment A4 (2026-12-01, about 17:50 +03, before any test prediction by the open models)
The lab RTX 5090 is in use by its owner since 16:09, so the open-model arm (5 decision models, 6 Qwen3.5 comparators,
DeBERTa NLI) runs on Colab Pro with one A100 instead, which is the hardware named in v1.0 ("Hardware"). Latency is
measured on that A100 after the same warm-up and is not compared with the hosted arms. The runtime rebuilds the frozen
item sets from the pinned datasets and the saved versioned arXiv IDs (make_sets.py, ARXIV_IDS mode) and stops unless both
files hash to the values in sets_meta.json; this rebuild was tested on the author's machine first and gave identical
files. Driver: colab_stage1.py; results are written to Google Drive and copied into the repository afterwards.
Hosted arms already finished before this amendment: Jev (11,596 calls, USD 0.29) and GPT-6 Luna; Gemini was running.

Note (2026-12-01, about 17:55 +03): Gemini Decision 1 rejects option names longer than 128 characters (HTTP 400; probed
with made-up text). This affects only IntentGrasp items whose options are long sentences. For Gemini, such a name is now
sent shortened (first 120 characters plus "...") while its full text stays in the option description; all other names
are sent unchanged. Rejected requests are no longer retried. The rows already stored for the other sets are kept.
Note to A4 (2026-12-01, 18:29 +03): Colab had no A100 free and assigned an NVIDIA L4, the second GPU named in v1.0
("Hardware"). The run uses the L4; the GPU name is logged at the start of the run and reported with the latency results.

Note (2026-12-01, about 23:45 +03, POST HOC: written after the hosted results and the Colab log lines for Laya, Beveridge,
Decider-2B, Kev-0.8B, Kev-4B and Qwen3.5-0.8B had been seen): on IntentGrasp all three hosted services scored at or below
the chance level of the saved items (accuracy 0.08-0.17; chance 0.175 given the number of options per item). Our mapping
was checked against the dataset: the gold option options[answer_index[0]] equals the dataset's answer_intent on every row
inspected. Several gold labels contradict the text, for example "What is the melting point of copper?" labelled "To ask
about other numbers" while "To ask about temperature" is an option. The primary endpoint stays as defined (all four Tier 2
sets). A sensitivity result without IntentGrasp is added and marked post hoc in the paper, together with the share of
IntentGrasp items on which all hosted services agree with each other and disagree with the gold label.

Note (2026-12-02, about 15:30 +03, after the open-model run finished; the analysis script was written after the run's log
lines with per-set accuracies had been seen): analysis details not spelled out above, fixed in experiment/analyze_stage1.py.
1. Bootstrap: the four Tier 2 sets are fixed; items are resampled with replacement within each set, paired across the two
   models compared, 2,000 resamples, seed 20261124; the interval is the 2.5th to 97.5th percentile of the resampled mean
   over sets. The difference-in-differences uses the same resamples.
2. Option-order flip: an item of the 250-item subset counts as flipped when the chosen option is not the same in the
   dataset order (main pass) and all three permutations. Items with a refusal or error in any of the four passes are left out.
3. ECE is top-label ECE (confidence = largest option probability). Temperature: one T per model on a log-spaced grid
   (0.05 to 20, 301 points) minimising NLL on the calibration items, applied as p^(1/T) renormalised.
4. Generative arm: compared with the scored readout of the same instruct model and with the decision model of that size.
5. Deviation: the supervised reference (ModernBERT-large fine-tuned on Tier 1 train splits, "Models and comparators") was
   not run; the paper says so. Latency was measured on the Colab L4 (A4 note), not on the lab machine.

## Amendment A5 (2026-12-03, about 13:00 +03, before any supervised model is trained or any of its predictions exists)
Reason: v1.0 named a supervised reference ("ModernBERT-large fine-tuned on the train split, fixed recipe, 3 seeds, only for
Tier 1 sets with a train split") but did not write the recipe, and it was not run in stage 1 (stated in the paper). A
review of the draft (GPT-6.1 Sol, 3 Dec) asked for it. The recipe below is fixed before training; nothing is tuned on test items.
- Model: answerdotai/ModernBERT-large, revision 45bb4654a4d5aaff24dd11d4781fa46d39bf8c13, sequence-classification head.
- Sets: BANKING77, SST-5, BoolQ, AG News (the Tier 1 sets; Tier 2 sets have no train split that fits the protocol).
- Training data: the train split of the pinned dataset revision (same label names as in make_sets.py). AG News is capped at
  20,000 items drawn by a seeded stratified sample (seed 20261124); the other train splits are used in full. Items in the
  frozen test sets come from test/validation splits and are never used.
- Input: text only for BANKING77, SST-5, AG News (max 128 tokens); question as first segment and passage as second for BoolQ
  (max 512 tokens, passage truncated).
- Recipe: AdamW, learning rate 2e-5, weight decay 0.01, linear schedule with 6% warm-up, 3 epochs, batch size 32 (BoolQ 16),
  bf16, no early stopping, no validation-based selection; the last checkpoint is used. Seeds 1, 2, 3.
- Evaluation: the 500 frozen test items of each set (sets.json, sha256 ae7b7fde...); per seed: accuracy, macro-F1, NLL,
  Brier, top-label ECE (same code as analyze_stage1.py); reported as mean and range over seeds. Latency: median and p95 at
  batch size one after 20 warm-up calls, seed 1, on the same Colab GPU type as stage 1 (NVIDIA L4) if available, else the
  GPU is reported. Option order does not apply (fixed label head) and is not measured.
- Role in the paper: a reference for what a small supervised model reaches where labelled training data exist; it is not a
  competitor and enters no primary endpoint.

### A5 run record (2026-12-03)
Ran on Colab, NVIDIA L4, 10:13-12:12 UTC, without changes to the recipe above (runner `experiment/colab_sup.py`, sets.json
hash verified at start). All 12 (seed, set) prediction files are complete (500 rows each; archive md5 72622807efc47c8dd3f90ebf2a329fea).
Analysis: `experiment/analyze_sup.py` -> `results/sup_analysis.json`. The comparison with stage-1 arms on Tier 1 is descriptive.
