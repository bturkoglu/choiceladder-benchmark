# Decision Models: A Survey — protocol (fixed 2026-11-23, before screening)

## Object of study
A **decision model** (also "System One model", "typed decision model") maps an input state plus a caller-defined,
finite set of options or questions (binary, categorical, ordinal, scores) to a probability distribution over exactly
those options, typically in one forward pass and without generating free text. Founding product: TypeSafe AI's Jev
(15 Sep 2026). Later: Laya (open), Elephant-1/Mammoth-1 (Base Labs), Gemini Decision 1 (11 Nov 2026), OpenAI/AWS
decision endpoints, CLEF, GLiDE, Chinese Decision, Intern-Decision and others.

## Search (cut-off 23 Nov 2026)
- arXiv API (title or abstract): "decision model(s)", "typed decision", "System One/1 model(s)", Jev, "decision encoder",
  Elephant-1, "Gemini Decision", Laya, "single-pass/one-pass decision", "Decision Index", TypeSafe; submitted 14 Sep–23 Nov 2026.
- OpenAlex (non-arXiv: Zenodo, OSF, Preprints.org, medRxiv, Research Square, journals), same terms, from 14 Sep 2026.
- Known prior syntheses (cited, not counted as primary): Tang & Zheng, arXiv 2609.32160 (28-paper audit, 26 Sep);
  Luo's Awesome-Jev evidence survey (GitHub draft); anonymous "Decisions, Not Tokens" draft.

## Eligibility
Include: the record's main subject is a decision model in the above sense — it builds, trains, distils, evaluates,
benchmarks, applies, attacks, audits or theorises about such models (closed or open).
Exclude: classical decision theory / MCDM / operations-research "decision models"; RL decision making; generic
classifiers or LLM-as-judge work that does not use or study a decision model; pure marketing pages; duplicates
(keep the latest version; companion data records are linked to their paper).

## Screening
Title/abstract screening by an LLM screener (three labels: include / exclude / unclear) with the criteria above;
unclear → full-text check. A random 10% of decisions is re-screened blind by a second model; agreement reported.

## Extraction (full text, page-anchored)
Per record: doc type; decision model(s) used (closed/open, size); how the decision is read out (decision head, label
logits, prefill-only, non-autoregressive, looped); task and domain; data; baselines (generative LLM, LLM-as-judge with
logprobs, fine-tuned encoder/classifier, kNN/embedding, rules); calibration metrics (ECE, Brier, selective risk);
latency/cost reported; evaluation hygiene (held-out, multiple seeds, pre-registration, contamination, option-order
tests, code/data released, peer review); headline result with verbatim quote and page; stated limitations.
Every claim used in the survey links to a verbatim quote; a script checks quotes against the text.

## Synthesis
Taxonomy (model construction × readout × use pattern × evaluation), application map, evidence audit (what was
compared against what), failure modes, and an updated reporting checklist building on the 14-item list of 2609.32160.
Counts are descriptive; no pooled effect sizes.

## Amendment 1 (2026-12-01): search update and cut-off 30 November 2026
A re-run of the arXiv query on 1 Dec 2026 (lit/gapcheck/arxiv_gap.py) showed three gaps in the 23 Nov search:
(1) 30 eligible records submitted 15-23 Nov that arXiv had not yet indexed on the search day; (2) 12 eligible records
before the cut-off that used terms we had not searched ("decision head", "System One" without "model", "without
generating"); (3) 40 eligible records submitted 24-30 Nov. All were screened with the same screener and criteria
(lit/gapcheck/screen). The cut-off moves to records submitted by 30 Nov 2026; the three extra terms join the search
string; the query is repeated once more shortly before posting to catch records indexed late. OpenAlex (non-arXiv)
is re-queried with the same terms (lit/gapcheck/openalex_gap.py). Eligibility, extraction and coding are unchanged.
Additions to Amendment 1 (2026-12-01, evening):
- OpenAlex re-query (lit/gapcheck/openalex_gap.py): 1,424 non-arXiv records since 14 Sep, 414 after a keyword prefilter,
  screened with the same prompt. 176 eligible or unclear records not yet in the corpus were added (many are Zenodo/OSF
  records indexed after 23 Nov; 67 are software, dataset or registration records and are handled by the existing
  artefact rule in dedup). Nine records about the Japanese encephalitis virus (JEV), which the "Jev" search term also
  matches, were excluded by a written rule (virus/vaccine terms and no language-model term) because the screening model
  declined that batch.
- Two records were read with Claude Sonnet instead of Opus because Opus declined them (biology-adjacent text): one
  screening batch (oa_000b) and one full-text extraction (arxiv_2611.05396). They are flagged in the release.
- Earlier syntheses (Tang & Zheng, arXiv 2609.32160; Roitman, arXiv 2610.33775) leave the primary count, as the original
  protocol requires; they stay in the related-work table.

## Amendment 2 (2026-12-01, before any coder-B label was seen): second coder for role and outcome
Reason: the human check (n = 76) agreed moderately with the LLM labels but is too small to test the builder/independent
gap, and the human labels did not show it. No second human round will be run.
- Frame: the 619 full-text studies of corpus v2 (analysis/code_b_frame.json, sha256 19c57bde373c6182...).
- Coder B: GPT-6 Astra through the Codex CLI (codex exec, read-only sandbox, ephemeral session, reasoning effort medium),
  a different model family from coder A (Claude Opus). Coder B reads the same page text (first 180,000 characters, as in
  extraction) with analysis/CODE_B_SPEC.md, which repeats coder A's definitions word for word, and never sees coder A's
  labels. One call per study; a failed call is retried up to three times; failures are reported, not filled.
- Pre-specified analysis (analysis/code_b_compare.py):
  (1) agreement A vs B: Cohen's kappa for outcome (5 classes and better/other/worse), own_model, builder vs not;
  (2) the main table (better/worse shares by role, full text, attack studies excluded, denominator = compared) computed
      separately with A's labels, with B's labels, and on the studies where A and B agree on both role and outcome;
  (3) the adjusted logistic model of the main analysis (same covariates, clustered by first author) with B's labels;
  (4) bootstrap 95% intervals (2,000 resamples) for the builder-minus-independent difference in "better" share, per coder.
- Reporting rule: the paper reports the gap per coder. If coder B's interval for the difference includes zero, the
  builder/independent association is described as coder-dependent and is not a headline result. Quotes given by coder B
  are machine-checked against the text; the share of exact matches is reported.

## Amendment 3 (2026-12-01, 22:45, before coder-C labels were collected): third coder
The user offered Gemini 4 Neon (subscription, Antigravity CLI `agy`) as a third coder, a third model family.
- Coder C: gemini-4-neon-medium via `agy -p --sandbox --json-schema`, run from an empty directory, same spec
  (analysis/CODE_B_SPEC.md), same text, same frame (analysis/code_b_frame.json); it sees neither A's nor B's labels.
  One test call on one study was made to check the tool (its label is not used; the study is coded again in the run).
- Added analysis (analysis/code_b_compare.py, run after both B and C finish): pairwise Cohen's kappa A-B, A-C, B-C and
  Fleiss' kappa for outcome and builder role; the main table and bootstrap difference per coder (A, B, C) and with the
  majority label (2 of 3 agree; studies with no majority on outcome or on role are left out and counted).
- Reporting rule (adds to Amendment 2, does not replace it): the builder/independent gap is a headline result only if the
  bootstrap interval excludes zero for coder B, coder C and the majority label. Otherwise the paper calls it coder-dependent.
Note to Amendments 2-3 (2026-12-01, 22:50, before any coder-B or coder-C label was analysed): coder B (GPT-6 Astra via the
Codex subscription) hit the subscription usage limit twice and coded 37 of the 619 studies; finishing would take about six
days, and AWS Bedrock is blocked by a budget stop. Coder B is therefore stopped at 37 studies. Coder C (Gemini 4 Neon) codes
all 619 and becomes the complete second coder: the Amendment 2 analysis and reporting rule are applied to coder C in place
of coder B (if C's bootstrap interval for the builder-minus-independent difference includes zero, the association is
described as coder-dependent). Coder B's 37 labels are reported only as a three-coder agreement check on that subset; no
majority-label analysis is run on the full frame.
