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
