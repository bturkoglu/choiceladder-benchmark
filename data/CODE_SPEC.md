# Second-pass coding spec (fixed categories). Input: structured extracts of studies. Output: JSON only.
For EACH record return an object with exactly these fields; use only the allowed values.
- "key": as given
- "domain_cat": one of agents_tools | clinical_biomed | review_screening_science | llm_eval_judge | safety_security |
  recsys_search | finance_business | legal_public_sector | education | language_nlp | multimodal_vision_speech |
  control_networks_timeseries | social_simulation | general_benchmark | other
- "use_pattern": list from standalone_classifier | judge_evaluator | router_gate_in_agent | guardrail_filter |
  reranker_retrieval | simulator_of_people | cascade_escalation | reward_signal | other
- "own_model": "yes" if the authors built, trained or sell the decision model that is the main subject;
  "no" if they only evaluate/use others' models; "mixed" if both are central.
- "strongest_baseline_class": class of the strongest baseline the study itself compared the decision model with:
  generative_llm | llm_logprob_readout | finetuned_encoder_or_classifier | other_decision_model | embedding_or_knn |
  rules_or_majority | human | none
- "failure_cats": list from option_order_or_wording | miscalibration_overconfidence | prompt_injection_hijack |
  domain_shift_transfer | ordinal_or_score_collapse | label_or_definition_sensitivity | bias_fairness |
  version_drift_reproducibility | input_length_or_context | multilingual_drop | adversarial_attack | other  (may be empty)
- "benchmarks": list of canonical public benchmark/dataset names used (e.g. "MedQA", "MMLU", "JevBench"); [] if only own data
- "access_main": closed_api | open_weights | both
- "mixed_type": only if outcome is "mixed": accuracy_lower_but_cheaper | wins_some_tasks_loses_others |
  better_calibration_similar_accuracy | other ; else null
Return {"records":[...]} with one object per input record, nothing else.
